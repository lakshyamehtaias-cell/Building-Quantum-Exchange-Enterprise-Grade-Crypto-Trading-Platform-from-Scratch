"""
Afterday Package Export - Studio to Viewer Compatible Format.
"""

import csv
import json
import zipfile
import io
from datetime import datetime
from typing import Optional
from .crypto import AfterdayCrypto, AfterdaySigner


class AfterdayPackageExporter:
    """Exports the current dashboard to .afterday package format for Viewer app."""

    @staticmethod
    def export_package(app, filepath: str, password: Optional[str] = None) -> bool:
        """Export the current state to .afterday package."""
        # Prepare data
        layout_data = {
            'pages': []
        }

        # Create page for each sheet
        for sheet_name in app.sheet_names:
            if sheet_name == "Data Source":
                continue

            page = {
                'name': sheet_name,
                'visualizations': []
            }

            # Get sheet state
            state = app.sheet_states.get(sheet_name, {})

            # Create visual representation
            visual = {
                'type': state.get('chart_type', 'Bar'),
                'x': state.get('selected_x', [''])[0] if state.get('selected_x') else '',
                'y': state.get('selected_y', [''])[0] if state.get('selected_y') else '',
                'title': sheet_name,
                'position': {'x': 40, 'y': 100, 'width': 350, 'height': 280}
            }
            page['visualizations'].append(visual)
            layout_data['pages'].append(page)

        # Prepare dataset
        dataset_data = app.loaded_data[:1000]  # Limit for performance

        # Create ZIP package
        package_buffer = io.BytesIO()
        with zipfile.ZipFile(package_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            # Metadata
            metadata = {
                'version': '2.0.0',
                'author': 'Afterday Studio',
                'timestamp': datetime.now().isoformat(),
                'signature': AfterdaySigner.generate_sha256_hash(json.dumps(layout_data).encode())
            }
            zf.writestr('meta.json', json.dumps(metadata, indent=2))

            # Layout
            zf.writestr('layout.json', json.dumps(layout_data, indent=2))

            # Theme
            theme = {
                'background': '#F8FAFC',
                'primary': '#2563EB',
                'font': 'Segoe UI'
            }
            zf.writestr('theme.json', json.dumps(theme, indent=2))

            # Dataset
            if dataset_data:
                csv_buffer = io.StringIO()
                if dataset_data:
                    writer = csv.DictWriter(csv_buffer, fieldnames=dataset_data[0].keys())
                    writer.writeheader()
                    writer.writerows(dataset_data)
                    zf.writestr('datasets/active_data.csv', csv_buffer.getvalue())

        package_bytes = package_buffer.getvalue()

        # Encrypt if password provided
        if password:
            encrypted = AfterdayCrypto.encrypt_package(package_bytes, password)
            with open(filepath, 'wb') as f:
                f.write(encrypted)
        else:
            with open(filepath, 'wb') as f:
                f.write(package_bytes)

        return True