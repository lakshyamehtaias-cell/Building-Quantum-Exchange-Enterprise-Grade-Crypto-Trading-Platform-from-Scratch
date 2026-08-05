"""
Serializer for Afterday Analytics (.afterday compatibility format).
"""

import json
import zipfile
import os
from typing import Any, Dict, List
from managers.dashboard_model import DashboardModel


class AfterdaySerializer:
    """Serializes complete BI projects to .afterday package format."""

    @staticmethod
    def serialize_project(
        project_name: str,
        worksheets: Dict[str, Any],
        dashboards: Dict[str, DashboardModel],
        data_sources: List[Any],
        stories: Dict[str, Any],
        themes: Dict[str, Any],
        bookmarks: Dict[str, Any],
        ai_metadata: Dict[str, Any],
    ) -> Dict[str, Any]:
        return {
            "version": "2.0.0",
            "project_name": project_name,
            "data_sources": data_sources,
            "worksheets": {
                ws_id: ws if isinstance(ws, dict) else ws.to_dict()
                for ws_id, ws in worksheets.items()
            },
            "dashboards": {
                db_id: db.to_dict() for db_id, db in dashboards.items()
            },
            "stories": stories,
            "themes": themes,
            "bookmarks": bookmarks,
            "ai_metadata": ai_metadata,
        }

    @staticmethod
    def save_afterday_file(file_path: str, project_payload: Dict[str, Any]):
        json_data = json.dumps(project_payload, indent=2)
        with zipfile.ZipFile(file_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            zipf.writestr("manifest.json", json_data)

    @staticmethod
    def load_afterday_file(file_path: str) -> Dict[str, Any]:
        with zipfile.ZipFile(file_path, "r") as zipf:
            json_str = zipf.read("manifest.json").decode("utf-8")
            return json.loads(json_str)