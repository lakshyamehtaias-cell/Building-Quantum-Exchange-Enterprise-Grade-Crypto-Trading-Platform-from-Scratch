class DashboardManager:
    """Manages dashboards inside Afterday Analytics."""

    def __init__(self, app=None):
        self.app = app
        self.dashboards = {}
        self.active_dashboard_id = None
        self._init_defaults()

    def _init_defaults(self):
        from managers.dashboard_model import DashboardModel
        import uuid
        db_id = str(uuid.uuid4())
        db = DashboardModel(db_id, "Main Dashboard")
        self.create_dashboard(db)
        self.active_dashboard_id = db_id

    def create_dashboard(self, dashboard):
        self.dashboards[dashboard.id] = dashboard
        return dashboard

    def get_dashboard(self, dashboard_id):
        return self.dashboards.get(dashboard_id)

    def delete_dashboard(self, dashboard_id):
        if dashboard_id in self.dashboards:
            del self.dashboards[dashboard_id]

    def update_dashboard(self, dashboard):
        self.dashboards[dashboard.id] = dashboard

    def get_all_dashboards(self):
        return list(self.dashboards.values())

    def get_active_dashboard(self):
        if not self.active_dashboard_id and self.dashboards:
            self.active_dashboard_id = list(self.dashboards.keys())[0]
        if self.active_dashboard_id:
            return self.dashboards.get(self.active_dashboard_id)
        return None
