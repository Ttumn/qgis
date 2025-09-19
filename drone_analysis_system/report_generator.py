# report_generator.py - Generates final reports in various formats.
import pandas as pd
from jinja2 import Environment, FileSystemLoader
import os
import datetime

class ReportGenerator:
    """
    Generates comprehensive reports from the analysis results, including
    HTML, XLSX, and potentially other formats.
    """
    def __init__(self, stats, alerts, grid_gdf, maps_dir="maps", output_dir="reports", templates_dir="templates"):
        """
        Initializes the report generator.

        Args:
            stats (dict): The statistics dictionary from StatisticalAnalyzer.
            alerts (list): The list of alerts from QualityController.
            grid_gdf (geopandas.GeoDataFrame): The grid with aggregated data.
            maps_dir (str): The directory where map images are stored.
            output_dir (str): The directory to save the final reports.
            templates_dir (str): The directory containing Jinja2 templates.
        """
        self.stats = stats
        self.alerts = alerts
        self.grid = grid_gdf
        self.output_dir = output_dir
        self.templates_dir = templates_dir

        # Get absolute paths for map images to ensure they link correctly in the HTML
        self.maps = [os.path.abspath(os.path.join(maps_dir, f)) for f in sorted(os.listdir(maps_dir)) if f.endswith('.png')]

    def run(self, formats=['html', 'xlsx']):
        """
        Generates reports in the specified formats.

        Args:
            formats (list): A list of report formats to generate (e.g., ['html', 'xlsx']).
        """
        print("Generating final reports...")
        if 'html' in formats:
            self.generate_html_report()
        if 'xlsx' in formats:
            self.generate_excel_report()
        print(f"All reports saved in '{self.output_dir}' directory.")

    def generate_html_report(self):
        """Generates a detailed HTML report using a Jinja2 template."""
        print("Generating HTML report...")
        try:
            from jinja2 import Environment, FileSystemLoader
        except ImportError:
            print("Warning: Jinja2 is not installed. Skipping HTML report. `pip install Jinja2`")
            return

        env = Environment(loader=FileSystemLoader(self.templates_dir))
        template = env.get_template('report_template.html')

        # Prepare context for the template
        overall_alert = next((item for item in self.alerts if item["title"] == "Calificación General"), None)

        context = {
            'timestamp': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'stats': self.stats,
            'alerts': self.alerts,
            'overall_alert': overall_alert,
            'kpis': self.stats.get('kpis', {}),
            'maps': self.maps
        }

        html_out = template.render(context)

        # Save the rendered HTML
        filename = os.path.join(self.output_dir, 'reporte_analisis_vuelo.html')
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html_out)
        print(f"  - Saved HTML report: {filename}")

    def generate_excel_report(self):
        """Generates a multi-sheet Excel report with detailed data."""
        print("Generating Excel report...")
        filename = os.path.join(self.output_dir, 'reporte_datos_vuelo.xlsx')

        try:
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                # Sheet 1: Resumen de KPIs
                kpi_df = pd.DataFrame.from_dict(self.stats.get('kpis', {}), orient='index', columns=['Valor'])
                kpi_df.index.name = 'Indicador'
                kpi_df.to_excel(writer, sheet_name='Resumen KPIs')

                # Sheet 2: Estadísticas Globales
                global_stats_df = pd.DataFrame.from_dict(self.stats.get('global_stats', {}), orient='index', columns=['Valor'])
                global_stats_df.index.name = 'Estadística'
                global_stats_df.to_excel(writer, sheet_name='Estadísticas Globales')

                # Sheet 3: Alertas de Calidad
                alerts_df = pd.DataFrame(self.alerts)
                alerts_df.to_excel(writer, sheet_name='Alertas de Calidad', index=False)

                # Sheet 4: Datos por Celda (Grid)
                # Drop the complex geometry column before saving to Excel
                if not self.grid.empty:
                    self.grid.drop(columns=['geometry']).to_excel(writer, sheet_name='Datos por Celda', index=False)
            print(f"  - Saved Excel report: {filename}")
        except ImportError:
            print("Warning: openpyxl is not installed. Skipping Excel report. `pip install openpyxl`")
        except Exception as e:
            print(f"An error occurred while generating the Excel report: {e}")
