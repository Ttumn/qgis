# drone_analysis_master.py - Main controller for the Drone Analysis System.
import os
import sys
import json

# Import all the component classes from the system
from .data_preparation import DataPreparator
from .polygon_generator import PolygonGenerator
from .statistical_analysis import StatisticalAnalyzer
from .quality_control import QualityController
from .thematic_mapping import ThematicMapper
from .report_generator import ReportGenerator

class DroneAnalysisMaster:
    """
    The main controller class that orchestrates the entire drone flight
    analysis pipeline from start to finish.
    """
    def __init__(self, gpkg_path):
        """
        Initializes the master analyzer with the path to the input GeoPackage file.

        Args:
            gpkg_path (str): The full path to the .gpkg file to be analyzed.
        """
        if not os.path.exists(gpkg_path):
            raise FileNotFoundError(f"The specified GeoPackage file does not exist: {gpkg_path}")
        self.gpkg_path = gpkg_path
        self.results = {}
        print(f"Drone Analysis System initialized for file: {gpkg_path}")

    def run_full_analysis(self):
        """
        Executes the entire analysis pipeline step-by-step.
        Each step feeds its output into the next, creating a complete analysis.

        Returns:
            dict: A dictionary containing the final results, including statistics
                  and alerts.
        """
        print("\n--- [PHASE 1/5] DATA PREPARATION ---")
        preparator = DataPreparator(self.gpkg_path)
        points_gdf = preparator.run()

        print("\n--- [PHASE 2/5] POLYGON GENERATION ---")
        poly_gen = PolygonGenerator(points_gdf)
        grid_gdf = poly_gen.run()

        print("\n--- [PHASE 3/5] STATISTICAL ANALYSIS ---")
        analyzer = StatisticalAnalyzer(points_gdf)
        stats = analyzer.run()

        print("\n--- [PHASE 4/5] QUALITY CONTROL ---")
        controller = QualityController(points_gdf, grid_gdf, stats)
        alerts = controller.run()

        print("\n--- [PHASE 5/5] MAP & REPORT GENERATION ---")
        # Generate visual maps first
        mapper = ThematicMapper(points_gdf, grid_gdf)
        mapper.run_all()

        # Generate data reports (HTML, XLSX)
        reporter = ReportGenerator(stats, alerts, grid_gdf)
        reporter.run()

        # Store the key results for programmatic access
        self.results = {
            'statistics': stats,
            'quality_alerts': alerts,
        }

        print("\n✅ ANALYSIS COMPLETE!")
        print("Reports have been saved to the 'reports' directory.")
        print("Maps have been saved to the 'maps' directory.")

        return self.results

# This block allows the script to be executed directly from the command line.
if __name__ == '__main__':
    # To run this, use the command:
    # python -m drone_analysis_system.drone_analysis_master /path/to/your/file.gpkg

    if len(sys.argv) != 2:
        print("Usage: python -m drone_analysis_system.drone_analysis_master <path_to_gpkg_file>")
        sys.exit(1)

    gpkg_file_path = sys.argv[1]

    try:
        # Initialize and run the entire analysis
        master_analyzer = DroneAnalysisMaster(gpkg_file_path)
        final_results = master_analyzer.run_full_analysis()

        print("\n--- FINAL RESULTS SUMMARY ---")
        # Pretty print the final dictionary of results
        print(json.dumps(final_results, indent=2))

    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred during analysis: {e}", file=sys.stderr)
        # In a real app, you might want to log the full traceback here
        sys.exit(1)
