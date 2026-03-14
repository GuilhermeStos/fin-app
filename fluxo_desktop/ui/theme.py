APP_STYLESHEET = """
QWidget {
    background-color: #0f1724;
    color: #f8fafc;
    font-size: 13px;
}

QMainWindow, QDialog {
    background-color: #0b1220;
}

QTabWidget::pane, QGroupBox, QFrame#CardFrame {
    border: 1px solid #203047;
    border-radius: 10px;
    background-color: #132034;
}

QTabBar::tab {
    background-color: #132034;
    border: 1px solid #203047;
    padding: 8px 14px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}

QTabBar::tab:selected {
    background-color: #1b304d;
}

QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox, QTableWidget {
    background-color: #0e1828;
    border: 1px solid #27405f;
    border-radius: 8px;
    padding: 6px;
}

QPushButton {
    background-color: #1f5e5b;
    border: none;
    border-radius: 8px;
    padding: 8px 14px;
    color: white;
}

QPushButton:hover {
    background-color: #287874;
}

QPushButton[variant="ghost"] {
    background-color: #1b304d;
}

QPushButton[variant="danger"] {
    background-color: #8b3340;
}

QHeaderView::section {
    background-color: #16263c;
    color: #dbeafe;
    padding: 6px;
    border: none;
}

QTableWidget {
    gridline-color: #243652;
}

QLabel[role="eyebrow"] {
    color: #facc15;
    font-size: 11px;
    font-weight: bold;
}

QLabel[role="muted"] {
    color: #94a3b8;
}

QLabel[role="metric"] {
    font-size: 24px;
    font-weight: bold;
}
"""

