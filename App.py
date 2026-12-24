import sys
import os
from PyQt5.QtWidgets import QApplication, QMainWindow
from PyQt5.QtCore import QThread, pyqtSignal
from ui_main import Ui_MainWindow
from dotenv import load_dotenv
from google import genai

env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(dotenv_path=env_path)
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None


class TopicLoadThread(QThread):
    topics_loaded = pyqtSignal(int, list)

    def __init__(self, request_id, selected_syllabus):
        super().__init__()
        self.request_id = request_id
        self.selected_syllabus = selected_syllabus

    def run(self):
        prompt = (
            f'List the mathematics topics for the syllabus/board: "{self.selected_syllabus}".\n\n'
            "Rules:\n"
            "- Output ONLY plain topic names, one topic per line.\n"
            "- Do NOT include exam paper titles, paper numbers, or section names (such as Paper 1, Paper 3, Pure Mathematics 1, Mechanics, or Statistics).\n"
            "- Do NOT include numbers, bullet points, dashes, or prefixes.\n"
            "- Do NOT use Markdown formatting such as **, *, #, or code blocks.\n"
            "- Do NOT write any introduction, explanation, commentary, or conclusion.\n"
            f'- If "{self.selected_syllabus}" is "N/A" or invalid/empty, output nothing at all.'
        )
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt
            )
            if not response or not response.text:
                self.topics_loaded.emit(self.request_id, [])
                return

            topics = [
                line.lstrip("-*• \t").strip()
                for line in response.text.splitlines()
                if line.lstrip("-*• \t").strip()
            ]
            self.topics_loaded.emit(self.request_id, topics)

        except Exception as e:
            self.topics_loaded.emit(self.request_id, [f"Error: {e}"])


class ContentLoadThread(QThread):
    content_loaded = pyqtSignal(int, str)

    def __init__(self, request, prompt):
        super().__init__()
        self.request = request
        self.prompt = prompt

    def run(self):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=self.prompt
            )
            if not response or not response.text:
                self.content_loaded.emit(self.request, "No response returned from Gemini.")
                return

            self.content_loaded.emit(self.request, response.text.strip())

        except Exception as e:
            self.content_loaded.emit(self.request, f"Error: {e}")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.ui.difficulty_combobox.setEnabled(False)
        self.ui.reveal_ans_Button.setEnabled(False)

        self.ui.syllabus_comboBox.currentTextChanged.connect(self.on_syllabus_changed)
        self.ui.study_combobox.currentTextChanged.connect(self.on_study_mode_changed)
        self.on_study_mode_changed(self.ui.study_combobox.currentText())
        self.ui.topic_combobox.clear()

        self.request_counter = 0
        self.holder = None
        self.content_counter = 0
        self.content_holder = None
        self.pending_answers = None

        self.ui.get_pushbutton.clicked.connect(self.on_button_clicked)
        self.ui.refresh_Button.clicked.connect(self.on_button_clicked)
        self.ui.reveal_ans_Button.clicked.connect(self.on_reveal_answers)

    def on_syllabus_changed(self, selected_syllabus):
        self.request_counter += 1
        self.ui.topic_combobox.clear()
        if selected_syllabus == "N/A" or client is None:
            return
        current_id = self.request_counter
        thread = TopicLoadThread(current_id, selected_syllabus)
        thread.topics_loaded.connect(self.on_topics_loaded)
        thread.finished.connect(thread.deleteLater)
        self.holder = thread
        thread.start()

    def on_topics_loaded(self, request_id, topics):
        if request_id != self.request_counter:
            return
        self.ui.topic_combobox.clear()
        self.ui.topic_combobox.addItems(topics)

    def on_study_mode_changed(self, study_mode):
        if study_mode.strip().lower() == "practice questions":
            self.ui.difficulty_combobox.setEnabled(True)
        else:
            self.ui.difficulty_combobox.setEnabled(False)

    def build_study_prompt(self):
        syllabus = self.ui.syllabus_comboBox.currentText()
        study_mode = self.ui.study_combobox.currentText()
        topic = self.ui.topic_combobox.currentText()
        difficulty = self.ui.difficulty_combobox.currentText()
        if study_mode.strip().lower() == "practice questions":
            return (
                f'Create 5 mathematics practice questions for syllabus/board "{syllabus}" '
                f'on the topic "{topic}" at "{difficulty}" difficulty.\n\n'
                "Rules:\n"
                "- First write the questions clearly numbered 1 to 5.\n"
                "- Do NOT include answers or worked solutions in the questions section.\n"
                "- Then write the exact marker line: ===ANSWERS===\n"
                "- After ===ANSWERS===, write the final answer and brief step-by-step solution for questions 1 to 5."
            )
        else:
            return (
                f'Generate "{study_mode}" for syllabus/board "{syllabus}" '
                f'on the topic "{topic}".\n\n'
                "Rules:\n"
                "- Keep explanations clear, structured, and accurate to the syllabus.\n"
                "- Use plain readable text or simple math notation without heavy markdown clutter."
            )

    def format_study_header(self):
        syllabus = self.ui.syllabus_comboBox.currentText().strip()
        topic = self.ui.topic_combobox.currentText().strip()
        study_mode = self.ui.study_combobox.currentText().strip()
        difficulty = self.ui.difficulty_combobox.currentText().strip()

        if study_mode.lower() == "practice questions":
            return f"{syllabus} | {topic} | {study_mode} | {difficulty}"
        return f"{syllabus} | {topic} | {study_mode}"

    def on_button_clicked(self):
        if client is None:
            self.ui.content_broswer.setPlainText("Missing GEMINI_API_KEY in .env.")
            self.ui.toolBox.setCurrentWidget(self.ui.page_2)
            return

        syllabus = self.ui.syllabus_comboBox.currentText().strip()
        topic = self.ui.topic_combobox.currentText().strip()
        study_mode = self.ui.study_combobox.currentText().strip()

        if syllabus == "N/A" or study_mode == "N/A" or not topic:
            return

        self.content_counter += 1
        current_id = self.content_counter
        self.pending_answers = None
        self.ui.reveal_ans_Button.setEnabled(False)

        prompt = self.build_study_prompt()
        self.ui.header_label.setText(self.format_study_header())
        self.ui.content_broswer.setPlainText("Loading.....")
        self.ui.toolBox.setCurrentWidget(self.ui.page_2)

        thread = ContentLoadThread(current_id, prompt)
        thread.content_loaded.connect(self.on_content_loaded)
        thread.finished.connect(thread.deleteLater)
        self.content_holder = thread
        thread.start()

    def on_content_loaded(self, request_id, text):
        if request_id != self.content_counter:
            return

        self.pending_answers = None
        self.ui.reveal_ans_Button.setEnabled(False)
        self.ui.header_label.setText(self.format_study_header())

        if "===ANSWERS===" in text:
            questions_part, answers_part = text.split("===ANSWERS===", 1)
            self.pending_answers = answers_part.strip()
            self.ui.content_broswer.setPlainText(questions_part.strip())
            if self.pending_answers:
                self.ui.reveal_ans_Button.setEnabled(True)
        else:
            self.ui.content_broswer.setPlainText(text)

    def on_reveal_answers(self):
        if not self.pending_answers:
            return
        current_text = self.ui.content_broswer.toPlainText().rstrip()
        self.ui.content_broswer.setPlainText(
            f"{current_text}\n\n--- Answers & Solutions ---\n{self.pending_answers}"
        )
        self.ui.reveal_ans_Button.setEnabled(False)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())