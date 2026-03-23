from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from prosys.services.project_service import ProjectService


class ProjectHomePanel(QWidget):
    project_loaded = pyqtSignal(object)

    def __init__(self, project_service: ProjectService, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.project_service = project_service

        self.project_name_edit = QLineEdit("Novo Projeto")
        self.description_edit = QTextEdit()
        self.parent_dir_edit = QLineEdit(str(self.project_service.default_project_parent()))
        self.recent_projects_list = QListWidget()

        self._build_ui()
        self.refresh_recent_projects()

    def _build_ui(self) -> None:
        root_layout = QVBoxLayout(self)

        create_group = QGroupBox("Projeto")
        create_form = QFormLayout(create_group)
        create_form.addRow("Nome", self.project_name_edit)
        create_form.addRow("Descricao", self.description_edit)

        parent_row = QHBoxLayout()
        browse_button = QPushButton("Escolher pasta")
        browse_button.clicked.connect(self._choose_parent_directory)
        parent_row.addWidget(self.parent_dir_edit)
        parent_row.addWidget(browse_button)
        create_form.addRow("Pasta base", parent_row)

        create_button = QPushButton("Criar projeto")
        create_button.clicked.connect(self._create_project)
        create_form.addRow("", create_button)

        recent_group = QGroupBox("Recentes")
        recent_layout = QVBoxLayout(recent_group)
        recent_layout.addWidget(QLabel("Duplo clique para abrir um projeto existente."))
        self.recent_projects_list.itemDoubleClicked.connect(self._open_recent_project)
        recent_layout.addWidget(self.recent_projects_list)

        root_layout.addWidget(create_group)
        root_layout.addWidget(recent_group)
        root_layout.addStretch(1)

    def refresh_recent_projects(self) -> None:
        self.recent_projects_list.clear()
        for project_path in self.project_service.recent_projects():
            item = QListWidgetItem(str(project_path))
            item.setData(256, project_path)
            self.recent_projects_list.addItem(item)

    def focus_primary_field(self) -> None:
        self.project_name_edit.setFocus()
        self.project_name_edit.selectAll()

    def reset_project_form(self) -> None:
        self.project_name_edit.setText("Novo Projeto")
        self.description_edit.clear()
        self.parent_dir_edit.setText(str(self.project_service.default_project_parent()))
        self.focus_primary_field()

    def load_project_directory(self, project_dir: Path) -> None:
        try:
            project = self.project_service.load_project(Path(project_dir))
        except Exception as exc:
            QMessageBox.critical(self, "Falha ao abrir projeto", str(exc))
            return
        self.project_loaded.emit(project)

    def _choose_parent_directory(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self,
            "Escolher pasta base",
            self.parent_dir_edit.text(),
        )
        if selected:
            self.parent_dir_edit.setText(selected)

    def _create_project(self) -> None:
        try:
            project = self.project_service.create_project(
                name=self.project_name_edit.text(),
                description=self.description_edit.toPlainText(),
                parent_directory=Path(self.parent_dir_edit.text()),
            )
        except Exception as exc:
            QMessageBox.critical(self, "Falha ao criar projeto", str(exc))
            return

        self.refresh_recent_projects()
        self.project_loaded.emit(project)

    def _open_recent_project(self, item: QListWidgetItem) -> None:
        project_path = item.data(256)
        self.load_project_directory(Path(project_path))
