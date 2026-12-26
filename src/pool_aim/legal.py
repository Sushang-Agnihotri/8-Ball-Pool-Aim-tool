"""First-run notice. The overlay and practice table only open after the user accepts it."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from PyQt5 import QtCore, QtWidgets

from . import config

# Raise this when the wording changes in a way that people must accept again.
NOTICE_VERSION = 1

NOTICE_HTML = """
<h3>Before you start</h3>
<p><b>Pool Aim is a free training and practice tool.</b> It draws lines that you place by hand. It never reads your
screen, controls a game or connects to the internet.</p>
<ul>
<li><b>Do not use it to gain an unfair advantage over other people.</b> Many online games ban aiming aids of any kind.
Using one can cost you your account, items or money, and that is your responsibility.</li>
<li><b>Never use it in matches for money, prizes, tournaments or betting.</b></li>
<li><b>Not affiliated.</b> This project is not made, endorsed or supported by Miniclip or any other game company.
Game names and trademarks belong to their owners.</li>
<li><b>No warranty.</b> The software is provided "as is" under the MIT License. The lines are estimates and can be
wrong. To the extent the law allows, the authors are not liable for any loss that comes from using it.</li>
</ul>
<p>Full text: DISCLAIMER.md, TERMS.md and PRIVACY.md in the project repository.</p>
"""


def consent_path() -> Path:
    return config.default_config_path().with_name("consent.json")


def accepted() -> bool:
    try:
        data = json.loads(consent_path().read_text(encoding="utf-8")[:4096])
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and data.get("notice_version") == NOTICE_VERSION


def record_acceptance() -> None:
    """Remember the choice on this computer only. Nothing is sent anywhere."""
    config.save(
        {"notice_version": NOTICE_VERSION, "accepted_at": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        consent_path(),
    )


class NoticeDialog(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pool Aim: please read")
        self.setWindowFlag(QtCore.Qt.WindowContextHelpButtonHint, False)
        self.setWindowFlag(QtCore.Qt.WindowStaysOnTopHint, True)
        layout = QtWidgets.QVBoxLayout(self)
        text = QtWidgets.QTextBrowser()
        text.setHtml(NOTICE_HTML)
        text.setMinimumSize(560, 360)
        layout.addWidget(text)
        self.fair = QtWidgets.QCheckBox("I will only use it for practice, or where the rules allow it.")
        self.risk = QtWidgets.QCheckBox("I understand that I use it at my own risk.")
        layout.addWidget(self.fair)
        layout.addWidget(self.risk)
        buttons = QtWidgets.QDialogButtonBox()
        self.accept_button = buttons.addButton("Accept and continue", QtWidgets.QDialogButtonBox.AcceptRole)
        buttons.addButton("Quit", QtWidgets.QDialogButtonBox.RejectRole)
        self.accept_button.setEnabled(False)
        for box in (self.fair, self.risk):
            box.toggled.connect(self._sync)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _sync(self):
        self.accept_button.setEnabled(self.fair.isChecked() and self.risk.isChecked())


def ensure_accepted() -> bool:
    if accepted():
        return True
    if NoticeDialog().exec_() != QtWidgets.QDialog.Accepted:
        return False
    try:
        record_acceptance()
    except OSError:
        pass  # a read-only profile just means the notice shows again next time
    return True
