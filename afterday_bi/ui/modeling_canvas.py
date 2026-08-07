from PySide6.QtWidgets import (
    QGraphicsView, QGraphicsScene, QGraphicsRectItem, QGraphicsLineItem,
    QGraphicsItem, QGraphicsTextItem, QMenu
)
from PySide6.QtGui import QPen, QBrush, QColor, QFont
from PySide6.QtCore import Qt, QPointF

class TableNodeItem(QGraphicsRectItem):
    """
    Visual Table node on the Data Model scene.
    Lists columns inside the table card.
    """
    def __init__(self, table_name: str, columns: list, x: float, y: float):
        super().__init__(0, 0, 160, 40 + len(columns) * 20)
        self.table_name = table_name
        self.columns = columns
        self.setPos(x, y)

        # Flags
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable | QGraphicsItem.ItemSendsGeometryChanges)

        # Style
        self.setPen(QPen(QColor("#0078d4"), 2))
        self.setBrush(QBrush(QColor("#252526")))

        # Header Label
        header = QGraphicsTextItem(f" {table_name}", self)
        header.setFont(QFont("Segoe UI", 10, QFont.Bold))
        header.setDefaultTextColor(QColor("#ffffff"))
        header.setPos(2, 2)

        # Column Labels
        for idx, col in enumerate(columns):
            col_item = QGraphicsTextItem(f"  ♦ {col}", self)
            col_item.setFont(QFont("Segoe UI", 8))
            col_item.setDefaultTextColor(QColor("#cccccc"))
            col_item.setPos(2, 30 + idx * 20)

        self.links = []

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionHasChanged:
            for link in self.links:
                link.update_line()
        return super().itemChange(change, value)


class RelationshipLinkItem(QGraphicsLineItem):
    """
    Visual Connection line connecting two Table Nodes (Star Schema Relationship).
    """
    def __init__(self, from_node: TableNodeItem, to_node: TableNodeItem, rel_info: dict):
        super().__init__()
        self.from_node = from_node
        self.to_node = to_node
        self.rel_info = rel_info

        self.setPen(QPen(QColor("#0078d4"), 2, Qt.DashLine))
        self.from_node.links.append(self)
        self.to_node.links.append(self)
        self.update_line()

    def update_line(self):
        # Calculate center-to-center line
        p1 = self.from_node.scenePos() + QPointF(80, 40)
        p2 = self.to_node.scenePos() + QPointF(80, 40)
        self.setLine(p1.x(), p1.y(), p2.x(), p2.y())


class ModelCanvasView(QGraphicsView):
    """
    Enterprise Modeling drag & drop relationship editor.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        from PySide6.QtGui import QPainter
        self.setRenderHint(QPainter.Antialiasing)
        self.setBackgroundBrush(QBrush(QColor("#1e1e1e")))
        self.nodes = {}

    def add_table_node(self, table_name: str, columns: list, x: float, y: float) -> TableNodeItem:
        node = TableNodeItem(table_name, columns, x, y)
        self._scene.addItem(node)
        self.nodes[table_name] = node
        return node

    def add_relationship_link(self, from_table: str, to_table: str, key_col: str, rel_type: str = "1:N"):
        from_n = self.nodes.get(from_table)
        to_n = self.nodes.get(to_table)
        if from_n and to_n:
            link = RelationshipLinkItem(from_n, to_n, {"key": key_col, "type": rel_type})
            self._scene.addItem(link)

    def clear_canvas(self):
        self._scene.clear()
        self.nodes.clear()
