"""
Spatial data utilities for AHRI surveillance dashboard
Handles geographic data, ward boundaries, and spatial aggregations
"""

import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, Polygon, MultiPolygon
from shapely.ops import unary_union
import folium
from folium import plugins
import json
import os
from typing import Dict, List, Tuple, Optional
import psycopg2
from sqlalchemy import create_engine, text
import logging
from datetime import datetime, timedelta
import random

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SpatialDataGenerator:
    """Generate synthetic spatial data for AHRI surveillance area"""
    
    def __init__(self):
        # Approximate bounds for uMkhanyakude district (Mtubatuba area)
        # Real coordinates around Hlabisa Hospital area
        self.bounds = {
            'south': -28.1,
            'north': -27.7,
            'west': 32.3,
            'east': 32.7
        }
        
        # Ward names based on actual KwaZulu-Natal wards in the area
        self.ward_names = [
            "Hlabisa Hospital Ward",
            "Mtubatuba Central",
            "Sodwana Bay",
            "KwaMsane",
            "Nibela",
            "Dukuduku",
            "Mpukunyoni",
            "Bhekuzulu",
            "Mbazwana",
            "Jozini Central",
            "Mkuze",
            "Nongoma"
        ]
        
    def generate_ward_boundaries(self) -> gpd.GeoDataFrame:
        """Generate synthetic ward boundary polygons"""
        wards = []
        
        # Create a grid-like structure with some irregularity
        lat_step = (self.bounds['north'] - self.bounds['south']) / 4
        lon_step = (self.bounds['east'] - self.bounds['west']) / 3
        
        ward_id = 1
        for i in range(4):
            for j in range(3):
                if ward_id > len(self.ward_names):
                    break
                    
                # Base coordinates
                south = self.bounds['south'] + i * lat_step
                north = south + lat_step
                west = self.bounds['west'] + j * lon_step
                east = west + lon_step
                
                # Add some randomness to make boundaries more realistic
                noise = 0.02
                coords = [
                    (west + random.uniform(-noise, noise), 
                     south + random.uniform(-noise, noise)),
                    (east + random.uniform(-noise, noise), 
                     south + random.uniform(-noise, noise)),
                    (east + random.uniform(-noise, noise), 
                     north + random.uniform(-noise, noise)),
                    (west + random.uniform(-noise, noise), 
                     north + random.uniform(-noise, noise)),
                    (west + random.uniform(-noise, noise), 
                     south + random.uniform(-noise, noise))  # Close polygon
                ]
                
                polygon = Polygon(coords)
                
                # Calculate area and centroid
                area_km2 = self._estimate_area_km2(polygon)
                centroid = polygon.centroid
                
                # Estimate population based on area and density
                population = int(area_km2 * random.uniform(80, 150))  # 80-150 people per km²
                
                wards.append({
                    'ward_id': ward_id,
                    'ward_name': self.ward_names[ward_id - 1],
                    'ward_code': f"KZN{ward_id:03d}",
                    'geometry': polygon,
                    'area_km2': area_km2,
                    'population': population,
                    'centroid_lat': centroid.y,
                    'centroid_lon': centroid.x,
                    'district': 'uMkhanyakude',
                    'province': 'KwaZulu-Natal'
                })
                
                ward_id += 1
        
        return gpd.GeoDataFrame(wards, crs='EPSG:4326')
    
    def _estimate_area_km2(self, polygon: Polygon) -> float:
        """Estimate area in km² (rough approximation)"""
        # Simple approximation using bounding box
        bounds = polygon.bounds
        lat_diff = bounds[3] - bounds[1]  # max_lat - min_lat
        lon_diff = bounds[2] - bounds[0]  # max_lon - min_lon
        
        # Approximate conversion to km (rough, for demo purposes)
        km_per_degree_lat = 111.0
        km_per_degree_lon = 111.0 * np.cos(np.radians((bounds[1] + bounds[3]) / 2))
        
        area_km2 = lat_diff * km_per_degree_lat * lon_diff * km_per_degree_lon
        return max(area_km2, 1.0)  # Minimum 1 km²
    
    def generate_health_facilities(self, wards_gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
        """Generate health facility locations within wards"""
        facilities = []
        facility_types = ['Hospital', 'Primary Clinic', 'Community Health Centre', 'Mobile Clinic Point']
        
        facility_id = 1
        for _, ward in wards_gdf.iterrows():
            # Number of facilities per ward (1-3)
            num_facilities = random.randint(1, 3)
            
            for i in range(num_facilities):
                # Generate random point within ward polygon
                point = self._random_point_in_polygon(ward.geometry)
                
                facility_name = f"{ward.ward_name} {facility_types[i % len(facility_types)]}"
                if facility_types[i % len(facility_types)] == 'Hospital':
                    facility_name = f"{ward.ward_name.split()[0]} Hospital"
                
                facilities.append({
                    'facility_id': facility_id,
                    'facility_name': facility_name,
                    'facility_type': facility_types[i % len(facility_types)],
                    'ward_id': ward.ward_id,
                    'ward_name': ward.ward_name,
                    'geometry': point,
                    'latitude': point.y,
                    'longitude': point.x,
                    'active': True,
                    'patient_capacity': random.randint(50, 500)
                })
                
                facility_id += 1
        
        return gpd.GeoDataFrame(facilities, crs='EPSG:4326')
    
    def _random_point_in_polygon(self, polygon: Polygon) -> Point:
        """Generate a random point within a polygon"""
        bounds = polygon.bounds
        while True:
            x = random.uniform(bounds[0], bounds[2])
            y = random.uniform(bounds[1], bounds[3])
            point = Point(x, y)
            if polygon.contains(point):
                return point

class SpatialDatabase:
    """Handle spatial database operations"""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.engine = create_engine(database_url)
        
    def setup_spatial_extensions(self):
        """Set up PostGIS extensions in the database"""
        try:
            with self.engine.connect() as conn:
                # Enable PostGIS extension
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis;"))
                conn.commit()
                logger.info("PostGIS extension enabled")
        except Exception as e:
            logger.error(f"Error setting up spatial extensions: {e}")
            raise
    
    def create_spatial_tables(self):
        """Create spatial tables for wards and facilities"""
        ward_table_sql = """
        CREATE TABLE IF NOT EXISTS wards (
            ward_id INTEGER PRIMARY KEY,
            ward_name VARCHAR(100) NOT NULL,
            ward_code VARCHAR(20) UNIQUE NOT NULL,
            district VARCHAR(50),
            province VARCHAR(50),
            area_km2 FLOAT,
            population INTEGER,
            centroid_lat FLOAT,
            centroid_lon FLOAT,
            geometry GEOMETRY(POLYGON, 4326),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_wards_geometry ON wards USING GIST (geometry);
        """
        
        facility_table_sql = """
        CREATE TABLE IF NOT EXISTS health_facilities (
            facility_id INTEGER PRIMARY KEY,
            facility_name VARCHAR(100) NOT NULL,
            facility_type VARCHAR(50),
            ward_id INTEGER REFERENCES wards(ward_id),
            latitude FLOAT,
            longitude FLOAT,
            patient_capacity INTEGER,
            active BOOLEAN DEFAULT TRUE,
            geometry GEOMETRY(POINT, 4326),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_facilities_geometry ON health_facilities USING GIST (geometry);
        CREATE INDEX IF NOT EXISTS idx_facilities_ward ON health_facilities (ward_id);
        """
        
        health_data_table_sql = """
        CREATE TABLE IF NOT EXISTS health_indicators (
            id SERIAL PRIMARY KEY,
            ward_id INTEGER REFERENCES wards(ward_id),
            indicator_type VARCHAR(50) NOT NULL,
            period_start DATE NOT NULL,
            period_end DATE NOT NULL,
            numerator INTEGER,
            denominator INTEGER,
            rate FLOAT,
            suppressed BOOLEAN DEFAULT FALSE,
            privacy_label VARCHAR(100),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_health_indicators_ward_type_period 
        ON health_indicators (ward_id, indicator_type, period_start);
        """
        
        try:
            with self.engine.connect() as conn:
                conn.execute(text(ward_table_sql))
                conn.execute(text(facility_table_sql))
                conn.execute(text(health_data_table_sql))
                conn.commit()
                logger.info("Spatial tables created successfully")
        except Exception as e:
            logger.error(f"Error creating spatial tables: {e}")
            raise
    
    def insert_wards(self, wards_gdf: gpd.GeoDataFrame):
        """Insert ward boundaries into database"""
        try:
            # Convert GeoDataFrame to PostGIS format
            wards_gdf.to_postgis('wards', self.engine, if_exists='replace', index=False)
            logger.info(f"Inserted {len(wards_gdf)} wards into database")
        except Exception as e:
            logger.error(f"Error inserting wards: {e}")
            raise
    
    def insert_facilities(self, facilities_gdf: gpd.GeoDataFrame):
        """Insert health facilities into database"""
        try:
            facilities_gdf.to_postgis('health_facilities', self.engine, if_exists='replace', index=False)
            logger.info(f"Inserted {len(facilities_gdf)} health facilities into database")
        except Exception as e:
            logger.error(f"Error inserting facilities: {e}")
            raise
    
    def get_ward_boundaries(self) -> gpd.GeoDataFrame:
        """Retrieve ward boundaries from database"""
        try:
            query = """
            SELECT ward_id, ward_name, ward_code, district, province, 
                   area_km2, population, centroid_lat, centroid_lon, geometry
            FROM wards 
            ORDER BY ward_id
            """
            gdf = gpd.read_postgis(query, self.engine, geom_col='geometry')
            return gdf
        except Exception as e:
            logger.error(f"Error retrieving ward boundaries: {e}")
            raise
    
    def get_facilities_in_ward(self, ward_id: int) -> gpd.GeoDataFrame:
        """Get health facilities in a specific ward"""
        try:
            query = """
            SELECT facility_id, facility_name, facility_type, ward_id,
                   latitude, longitude, patient_capacity, active, geometry
            FROM health_facilities 
            WHERE ward_id = %s AND active = TRUE
            ORDER BY facility_name
            """
            gdf = gpd.read_postgis(query, self.engine, geom_col='geometry', params=[ward_id])
            return gdf
        except Exception as e:
            logger.error(f"Error retrieving facilities for ward {ward_id}: {e}")
            raise

class MapVisualization:
    """Create interactive maps for health indicators"""
    
    def __init__(self, center_lat: float = -27.9, center_lon: float = 32.5):
        self.center_lat = center_lat
        self.center_lon = center_lon
        
    def create_choropleth_map(self, wards_gdf: gpd.GeoDataFrame, 
                             indicator_data: pd.DataFrame,
                             indicator_column: str,
                             title: str = "Health Indicator Map") -> folium.Map:
        """Create a choropleth map for health indicators"""
        
        # Create base map
        m = folium.Map(
            location=[self.center_lat, self.center_lon],
            zoom_start=10,
            tiles='OpenStreetMap'
        )
        
        # Merge ward boundaries with indicator data
        ward_data = wards_gdf.merge(
            indicator_data, 
            left_on='ward_id', 
            right_on='ward_id', 
            how='left'
        )
        
        # Handle missing data
        ward_data[indicator_column] = ward_data[indicator_column].fillna(0)
        
        # Create choropleth layer
        folium.Choropleth(
            geo_data=ward_data.__geo_interface__,
            name=title,
            data=ward_data,
            columns=['ward_id', indicator_column],
            key_on='feature.properties.ward_id',
            fill_color='YlOrRd',
            fill_opacity=0.7,
            line_opacity=0.2,
            legend_name=title,
            nan_fill_color='lightgray',
            nan_fill_opacity=0.3
        ).add_to(m)
        
        # Add ward labels
        for _, ward in ward_data.iterrows():
            if not pd.isna(ward['centroid_lat']) and not pd.isna(ward['centroid_lon']):
                # Create popup text
                value = ward[indicator_column]
                if ward.get('suppressed', False):
                    popup_text = f"<strong>{ward['ward_name']}</strong><br>Value: Suppressed"
                else:
                    popup_text = f"<strong>{ward['ward_name']}</strong><br>Value: {value:.1f}"
                
                folium.CircleMarker(
                    location=[ward['centroid_lat'], ward['centroid_lon']],
                    radius=3,
                    popup=popup_text,
                    color='black',
                    fillColor='white',
                    fillOpacity=0.8
                ).add_to(m)
        
        # Add layer control
        folium.LayerControl().add_to(m)
        
        return m
    
    def create_facility_map(self, wards_gdf: gpd.GeoDataFrame, 
                           facilities_gdf: gpd.GeoDataFrame) -> folium.Map:
        """Create a map showing health facilities"""
        
        # Create base map
        m = folium.Map(
            location=[self.center_lat, self.center_lon],
            zoom_start=10,
            tiles='OpenStreetMap'
        )
        
        # Add ward boundaries
        folium.GeoJson(
            wards_gdf.__geo_interface__,
            style_function=lambda feature: {
                'fillColor': 'lightblue',
                'color': 'black',
                'weight': 2,
                'fillOpacity': 0.3,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=['ward_name', 'population'],
                aliases=['Ward:', 'Population:'],
                sticky=True
            )
        ).add_to(m)
        
        # Add health facilities
        facility_colors = {
            'Hospital': 'red',
            'Primary Clinic': 'blue',
            'Community Health Centre': 'green',
            'Mobile Clinic Point': 'orange'
        }
        
        for _, facility in facilities_gdf.iterrows():
            color = facility_colors.get(facility['facility_type'], 'gray')
            
            folium.CircleMarker(
                location=[facility['latitude'], facility['longitude']],
                radius=8,
                popup=f"<strong>{facility['facility_name']}</strong><br>"
                      f"Type: {facility['facility_type']}<br>"
                      f"Capacity: {facility['patient_capacity']}",
                color=color,
                fillColor=color,
                fillOpacity=0.8
            ).add_to(m)
        
        # Add legend
        legend_html = '''
        <div style="position: fixed; 
                    bottom: 50px; left: 50px; width: 200px; height: 120px; 
                    background-color: white; border:2px solid grey; z-index:9999; 
                    font-size:14px; padding: 10px">
        <p><b>Health Facilities</b></p>
        <p><i class="fa fa-circle" style="color:red"></i> Hospital</p>
        <p><i class="fa fa-circle" style="color:blue"></i> Primary Clinic</p>
        <p><i class="fa fa-circle" style="color:green"></i> Community Health Centre</p>
        <p><i class="fa fa-circle" style="color:orange"></i> Mobile Clinic Point</p>
        </div>
        '''
        m.get_root().html.add_child(folium.Element(legend_html))
        
        return m

def initialize_spatial_infrastructure(database_url: str) -> Tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Initialize the complete spatial infrastructure"""
    logger.info("Starting spatial infrastructure initialization...")
    
    # Create spatial database handler
    spatial_db = SpatialDatabase(database_url)
    
    # Set up PostGIS extensions
    spatial_db.setup_spatial_extensions()
    
    # Create spatial tables
    spatial_db.create_spatial_tables()
    
    # Generate synthetic spatial data
    generator = SpatialDataGenerator()
    
    # Generate ward boundaries
    logger.info("Generating ward boundaries...")
    wards_gdf = generator.generate_ward_boundaries()
    
    # Generate health facilities
    logger.info("Generating health facilities...")
    facilities_gdf = generator.generate_health_facilities(wards_gdf)
    
    # Insert data into database
    logger.info("Inserting spatial data into database...")
    spatial_db.insert_wards(wards_gdf)
    spatial_db.insert_facilities(facilities_gdf)
    
    logger.info("Spatial infrastructure initialization complete!")
    
    return wards_gdf, facilities_gdf