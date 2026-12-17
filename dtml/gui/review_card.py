"""One card per found mod: what it is, where it goes, the checks, and Install."""
from __future__ import annotations

from typing import Callable

from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from ..checks import Issue

LOADER_BANNER = ("Loader mod: changes game code. While it's on, you can't join players who don't have the same "
                 "mods. Use the Multiplayer-safe switch before joining.")
ICON = {"error": "❌", "warn": "⚠️"}


class ReviewCard(QFrame):
    def __init__(self, title: str, subtitle: str, issues: list[Issue], banner: bool,
                 on_install: Callable[["ReviewCard"], None] | None, on_dismiss: Callable[["ReviewCard"], None],
                 notes: list[str] = (), install_label: str = "Install"):
        super().__init__()
        self.setObjectName("card")
        self.issues = issues
        self._on_install = on_install
        errors = any(i.level == "error" for i in issues)
        warns = any(i.level == "warn" for i in issues)
        self.installable = on_install is not None and not errors

        lay = QVBoxLayout(self)
        t = QLabel(title)
        t.setStyleSheet("font-size: 12pt; font-weight: 600;")
        lay.addWidget(t)
        s = QLabel(subtitle)
        s.setObjectName("sub")
        s.setWordWrap(True)
        lay.addWidget(s)
        self._banner = None
        if banner:
            self._banner = QLabel(LOADER_BANNER)
            self._banner.setObjectName("banner")
            self._banner.setWordWrap(True)
            lay.addWidget(self._banner)
        for n in notes:
            lay.addWidget(QLabel(n))
        if not issues and on_install is not None:
            lay.addWidget(QLabel("✅ All checks passed"))
        self._lines = []
        for i in issues:
            q = QLabel(f"{ICON[i.level]}  {i.text}")
            q.setWordWrap(True)
            self._lines.append(q.text())
            lay.addWidget(q)

        row = QHBoxLayout()
        row.addStretch(1)
        dismiss = QPushButton("Dismiss")
        dismiss.clicked.connect(lambda: on_dismiss(self))
        row.addWidget(dismiss)
        self.anyway_button = QPushButton("Install anyway")
        self.anyway_button.setVisible(self.installable and warns)
        self.anyway_button.clicked.connect(self.install)
        row.addWidget(self.anyway_button)
        self.install_button = QPushButton(install_label)
        self.install_button.setObjectName("primary")
        self.install_button.setEnabled(self.installable and not warns)
        self.install_button.setVisible(on_install is not None)
        self.install_button.clicked.connect(self.install)
        row.addWidget(self.install_button)
        lay.addLayout(row)

    @property
    def clean(self) -> bool:
        return self.installable and not self.issues

    def install(self) -> None:
        if self.installable and self._on_install:
            self._on_install(self)

    def issue_text(self) -> str:
        return "\n".join(self._lines)

    def banner_text(self) -> str:
        return self._banner.text() if self._banner else ""
