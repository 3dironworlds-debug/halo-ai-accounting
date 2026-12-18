from PySide6.QtWidgets import QComboBox
from PySide6.QtCore import Qt

def set_combo_items(combo: QComboBox, rows: list[dict], label_keys: tuple[str, ...], id_key: str = "id") -> None:
    combo.clear()
    for row in rows:
        label = " - ".join(str(row.get(k, "")) for k in label_keys)
        combo.addItem(label, row[id_key])

def current_combo_id(combo: QComboBox) -> int | None:
    value = combo.currentData()
    return int(value) if value is not None else None
