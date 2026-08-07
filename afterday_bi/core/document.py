class Command:
    """Interface for command execution to support Undo/Redo operations."""
    def execute(self):
        pass
    def undo(self):
        pass

class CommandHistory:
    def __init__(self):
        self.undo_stack = []
        self.redo_stack = []

    def execute(self, command: Command):
        command.execute()
        self.undo_stack.append(command)
        self.redo_stack.clear()

    def undo(self):
        if not self.undo_stack:
            return False
        cmd = self.undo_stack.pop()
        cmd.undo()
        self.redo_stack.append(cmd)
        return True

    def redo(self):
        if not self.redo_stack:
            return False
        cmd = self.redo_stack.pop()
        cmd.execute()
        self.undo_stack.append(cmd)
        return True

    def can_undo(self) -> bool:
        return len(self.undo_stack) > 0

    def can_redo(self) -> bool:
        return len(self.redo_stack) > 0


class DocumentState:
    """Global document/project state that matches layout structure."""
    def __init__(self, package_model=None):
        from .file_package import AfterdayFilePackage
        self.package = package_model if package_model else AfterdayFilePackage()
        self.history = CommandHistory()
        self.current_page_idx = 0
        self.dirty = False

    def add_visual(self, page_idx: int, visual_data: dict):
        class AddVisualCommand(Command):
            def __init__(self, doc, p_idx, vis):
                self.doc = doc
                self.p_idx = p_idx
                self.vis = vis
            def execute(self):
                self.doc.package.dashboard["pages"][self.p_idx]["visuals"].append(self.vis)
                self.doc.dirty = True
            def undo(self):
                self.doc.package.dashboard["pages"][self.p_idx]["visuals"].remove(self.vis)
                self.doc.dirty = True

        self.history.execute(AddVisualCommand(self, page_idx, visual_data))

    def update_visual(self, page_idx: int, visual_id: str, new_properties: dict):
        class UpdateVisualCommand(Command):
            def __init__(self, doc, p_idx, vis_id, props):
                self.doc = doc
                self.p_idx = p_idx
                self.vis_id = vis_id
                self.props = props
                self.old_props = {}
            def execute(self):
                for vis in self.doc.package.dashboard["pages"][self.p_idx]["visuals"]:
                    if vis.get("id") == self.vis_id:
                        self.old_props = {k: vis.get(k) for k in self.props.keys()}
                        vis.update(self.props)
                        break
                self.doc.dirty = True
            def undo(self):
                for vis in self.doc.package.dashboard["pages"][self.p_idx]["visuals"]:
                    if vis.get("id") == self.vis_id:
                        vis.update(self.old_props)
                        break
                self.doc.dirty = True

        self.history.execute(UpdateVisualCommand(self, page_idx, visual_id, new_properties))

    def remove_visual(self, page_idx: int, visual_id: str):
        class RemoveVisualCommand(Command):
            def __init__(self, doc, p_idx, vis_id):
                self.doc = doc
                self.p_idx = p_idx
                self.vis_id = vis_id
                self.removed_vis = None
            def execute(self):
                pages = self.doc.package.dashboard["pages"]
                for vis in list(pages[self.p_idx]["visuals"]):
                    if vis.get("id") == self.vis_id:
                        self.removed_vis = vis
                        pages[self.p_idx]["visuals"].remove(vis)
                        break
                self.doc.dirty = True
            def undo(self):
                if self.removed_vis:
                    self.doc.package.dashboard["pages"][self.p_idx]["visuals"].append(self.removed_vis)
                self.doc.dirty = True

        self.history.execute(RemoveVisualCommand(self, page_idx, visual_id))

    def add_relationship(self, rel: dict):
        class AddRelationshipCommand(Command):
            def __init__(self, doc, r):
                self.doc = doc
                self.r = r
            def execute(self):
                self.doc.package.relationships.append(self.r)
                self.doc.dirty = True
            def undo(self):
                self.doc.package.relationships.remove(self.r)
                self.doc.dirty = True
        self.history.execute(AddRelationshipCommand(self, rel))

    def remove_relationship(self, rel: dict):
        class RemoveRelationshipCommand(Command):
            def __init__(self, doc, r):
                self.doc = doc
                self.r = r
            def execute(self):
                self.doc.package.relationships.remove(self.r)
                self.doc.dirty = True
            def undo(self):
                self.doc.package.relationships.append(self.r)
                self.doc.dirty = True
        self.history.execute(RemoveRelationshipCommand(self, rel))
