"""
Phase 2 integration for AHRI surveillance dashboard
Integrates privacy protection, spatial data, and population health indicators
"""

import streamlit as st
import pandas as pd
import geopandas as gpd
import folium
from streamlit_folium import st_folium
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os
from typing import Dict, List, Optional
import logging

# Import our custom modules
from privacy_utils import PrivacyProtectionService, PrivacyConfig
from spatial_utils import SpatialDataGenerator, SpatialDatabase, MapVisualization, initialize_spatial_infrastructure
from health_indicators import PopulationHealthDataGenerator, HealthIndicatorConfig, HealthIndicatorAnalyzer

logger = logging.getLogger(__name__)

class Phase2Dashboard:
    """Phase 2 dashboard integrating population signals with privacy protection"""
    
    def __init__(self):
        # Initialize privacy protection
        self.privacy_config = PrivacyConfig(
            small_cell_threshold=10,
            enable_secondary_suppression=True,
            enable_differential_privacy=False,  # Start with DP disabled
            epsilon_per_indicator=0.5,
            max_privacy_budget=10.0
        )
        self.privacy_service = PrivacyProtectionService(self.privacy_config)
        
        # Initialize spatial and health data generators
        self.spatial_generator = SpatialDataGenerator()
        self.health_generator = PopulationHealthDataGenerator()
        
        # Cache for spatial data
        if 'wards_gdf' not in st.session_state:
            self._initialize_spatial_data()
        
        if 'health_indicators' not in st.session_state:
            self._generate_health_indicators()
    
    def _initialize_spatial_data(self):
        """Initialize spatial data (cached in session state)"""
        try:
            # Generate ward boundaries and facilities
            wards_gdf = self.spatial_generator.generate_ward_boundaries()
            facilities_gdf = self.spatial_generator.generate_health_facilities(wards_gdf)
            
            # Cache in session state
            st.session_state.wards_gdf = wards_gdf
            st.session_state.facilities_gdf = facilities_gdf
            
            logger.info("Spatial data initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing spatial data: {e}")
            # Fallback to empty GeoDataFrames
            st.session_state.wards_gdf = gpd.GeoDataFrame()
            st.session_state.facilities_gdf = gpd.GeoDataFrame()
    
    def _generate_health_indicators(self):
        """Generate health indicators data (cached in session state)"""
        try:
            wards_gdf = st.session_state.wards_gdf
            
            if len(wards_gdf) == 0:
                st.session_state.health_indicators = pd.DataFrame()
                return
            
            # Create population dictionary
            populations = {row.ward_id: row.population for _, row in wards_gdf.iterrows()}
            ward_ids = list(populations.keys())
            
            # Generate 5 months of data to ensure coverage for all time period selections
            end_date = datetime.now()
            start_date = end_date - timedelta(weeks=20)
            
            # Generate health indicators
            health_data = self.health_generator.generate_all_indicators(
                ward_ids, start_date, end_date, populations
            )
            
            st.session_state.health_indicators = health_data
            logger.info(f"Generated {len(health_data)} health indicator records")
            
        except Exception as e:
            logger.error(f"Error generating health indicators: {e}")
            st.session_state.health_indicators = pd.DataFrame()
    
    def render_population_signals_dashboard(self):
        """Render the main Population Signals dashboard"""
        st.markdown("### 🌍 Population Signals - Privacy-Protected Health Indicators")
        
        # Privacy controls in sidebar
        self._render_privacy_controls()
        
        # Main dashboard content
        col1, col2 = st.columns([2, 1])
        
        with col1:
            self._render_geographic_visualization()
        
        with col2:
            self._render_indicator_summary()
            self._render_privacy_meter()
    
    def _render_privacy_controls(self):
        """Render privacy protection controls in sidebar"""
        st.sidebar.markdown("## 🔒 Privacy Controls")
        
        # Small-cell suppression threshold
        threshold = st.sidebar.slider(
            "Small-cell threshold",
            min_value=5,
            max_value=20,
            value=self.privacy_config.small_cell_threshold,
            help="Suppress area×time cells with counts below this threshold"
        )
        
        # Differential privacy toggle
        enable_dp = st.sidebar.checkbox(
            "Enable Differential Privacy",
            value=self.privacy_config.enable_differential_privacy,
            help="Add calibrated noise to protect privacy"
        )
        
        if enable_dp:
            epsilon = st.sidebar.slider(
                "Privacy budget (ε)",
                min_value=0.1,
                max_value=2.0,
                value=self.privacy_config.epsilon_per_indicator,
                step=0.1,
                help="Lower values = more privacy, less accuracy"
            )
        else:
            epsilon = self.privacy_config.epsilon_per_indicator
        
        # Update privacy configuration
        if (threshold != self.privacy_config.small_cell_threshold or 
            enable_dp != self.privacy_config.enable_differential_privacy or
            epsilon != self.privacy_config.epsilon_per_indicator):
            
            self.privacy_config.small_cell_threshold = threshold
            self.privacy_config.enable_differential_privacy = enable_dp
            self.privacy_config.epsilon_per_indicator = epsilon
            
            # Recreate privacy service with new config
            self.privacy_service = PrivacyProtectionService(self.privacy_config)
            
            # Clear cached protected data to force refresh
            if 'protected_indicators' in st.session_state:
                del st.session_state['protected_indicators']
    
    def _render_geographic_visualization(self):
        """Render the geographic map visualization"""
        health_data = st.session_state.health_indicators
        wards_gdf = st.session_state.wards_gdf
        
        if len(health_data) == 0 or len(wards_gdf) == 0:
            st.warning("No spatial or health data available for visualization")
            return
        
        # Indicator selection
        available_indicators = health_data['indicator_type'].unique()
        selected_indicator = st.selectbox(
            "Select Health Indicator",
            options=available_indicators,
            format_func=lambda x: {
                'hiv_testing_coverage': 'HIV Testing Coverage',
                'viral_load_suppression': 'Viral Load Suppression',
                'tb_notifications': 'TB Notifications (per 100k)'
            }.get(x, x)
        )
        
        # Time period selection
        latest_date = pd.to_datetime(health_data['period_start']).max()
        time_options = {
            'Last Week': latest_date - timedelta(weeks=1),
            'Last Month': latest_date - timedelta(weeks=4),
            'Last 3 Months': latest_date - timedelta(weeks=12)
        }
        
        selected_period = st.selectbox("Time Period", list(time_options.keys()))
        start_date = time_options[selected_period]
        
        # Filter and aggregate health data
        filtered_data = health_data[
            (health_data['indicator_type'] == selected_indicator) &
            (pd.to_datetime(health_data['period_start']) >= start_date)
        ].copy()
        
        if len(filtered_data) == 0:
            st.warning(f"No data available for {selected_indicator} in selected time period")
            return
        
        # Aggregate by ward (average rate over time period)
        ward_summary = filtered_data.groupby('ward_id').agg({
            'numerator': 'sum',
            'denominator': 'sum',
            'rate': 'mean'
        }).reset_index()
        
        # Apply privacy protection
        protected_data = self._apply_privacy_protection(ward_summary, selected_indicator)
        
        # Create map
        self._create_choropleth_map(protected_data, selected_indicator)
    
    def _apply_privacy_protection(self, data: pd.DataFrame, indicator_name: str) -> pd.DataFrame:
        """Apply privacy protection to health indicator data"""
        
        # Check cache first
        cache_key = f"{indicator_name}_{self.privacy_config.small_cell_threshold}_{self.privacy_config.enable_differential_privacy}"
        
        if 'protected_indicators' not in st.session_state:
            st.session_state.protected_indicators = {}
        
        if cache_key in st.session_state.protected_indicators:
            return st.session_state.protected_indicators[cache_key]
        
        # Apply privacy protection
        try:
            result = self.privacy_service.protect_health_indicator(
                data.copy(),
                indicator_name,
                'numerator',  # count column
                'ward_id',    # area column
                None          # no time column for aggregated data
            )
            
            protected_data = result['data']
            
            # Cache the result
            st.session_state.protected_indicators[cache_key] = protected_data
            
            # Show privacy summary
            if result['suppressed_count'] > 0:
                st.info(f"🔒 Privacy applied: {result['suppressed_count']} small cells suppressed")
            
            if result['privacy_budget_used'] > 0:
                st.info(f"🎲 Differential privacy: ε={result['privacy_budget_used']:.1f} used")
            
            return protected_data
            
        except Exception as e:
            logger.error(f"Error applying privacy protection: {e}")
            return data
    
    def _create_choropleth_map(self, data: pd.DataFrame, indicator_name: str):
        """Create choropleth map for health indicators"""
        wards_gdf = st.session_state.wards_gdf
        
        # Merge ward boundaries with indicator data
        map_data = wards_gdf.merge(data, left_on='ward_id', right_on='ward_id', how='left')
        
        # Handle suppressed values for mapping
        map_data['display_rate'] = map_data['rate'].copy()
        
        # Handle suppressed column safely
        if 'suppressed' in map_data.columns:
            suppressed_mask = map_data['suppressed'].fillna(False)
        else:
            suppressed_mask = pd.Series([False] * len(map_data), index=map_data.index)
        
        map_data.loc[suppressed_mask, 'display_rate'] = 0  # Show suppressed areas as 0
        
        # Create the map using Plotly (simpler than Folium for Streamlit)
        fig = px.choropleth_mapbox(
            map_data,
            geojson=map_data.__geo_interface__,
            locations='ward_id',
            color='display_rate',
            color_continuous_scale='Viridis',
            hover_data=['ward_name', 'population'],
            hover_name='ward_name',
            mapbox_style='open-street-map',
            zoom=9,
            center={'lat': -27.9, 'lon': 32.5},
            opacity=0.6,
            title=f'{indicator_name.replace("_", " ").title()} by Ward'
        )
        
        fig.update_layout(height=500, margin={"r":0,"t":50,"l":0,"b":0})
        
        # Add suppression indicator to title
        suppressed_count = suppressed_mask.sum()
        if suppressed_count > 0:
            fig.update_layout(
                title=f'{indicator_name.replace("_", " ").title()} by Ward (🔒 {suppressed_count} areas suppressed)'
            )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Add privacy disclaimer
        if suppressed_count > 0:
            st.caption(f"🔒 Areas with fewer than {self.privacy_config.small_cell_threshold} cases are suppressed for privacy protection")
        
        if self.privacy_config.enable_differential_privacy:
            st.caption(f"🎲 Differential privacy applied (ε={self.privacy_config.epsilon_per_indicator})")
    
    def _render_indicator_summary(self):
        """Render summary statistics for health indicators"""
        st.markdown("#### 📊 Indicator Summary")
        
        health_data = st.session_state.health_indicators
        
        if len(health_data) == 0:
            st.warning("No health data available")
            return
        
        # Calculate latest values for each indicator
        latest_data = health_data.sort_values('period_start').groupby('indicator_type').tail(12)  # Last 12 wards
        
        summary_stats = latest_data.groupby('indicator_type').agg({
            'rate': ['mean', 'min', 'max', 'count']
        }).round(3)
        
        # Display metrics
        for indicator in summary_stats.index:
            mean_rate = summary_stats.loc[indicator, ('rate', 'mean')]
            count = summary_stats.loc[indicator, ('rate', 'count')]
            
            # Format based on indicator type
            if indicator == 'tb_notifications':
                display_value = f"{mean_rate:.1f}/100k"
            else:
                display_value = f"{mean_rate:.1%}"
            
            indicator_display = indicator.replace('_', ' ').title()
            
            st.metric(
                label=indicator_display,
                value=display_value,
                help=f"Average across {count} wards"
            )
    
    def _render_privacy_meter(self):
        """Render privacy budget meter"""
        st.markdown("#### 🛡️ Privacy Protection Status")
        
        # Get privacy dashboard data
        privacy_data = self.privacy_service.get_privacy_dashboard_data()
        
        # Privacy configuration
        config = privacy_data['privacy_config']
        st.markdown(f"**Small-cell threshold:** {config['small_cell_threshold']}")
        st.markdown(f"**Differential Privacy:** {'✅ Enabled' if config['differential_privacy_enabled'] else '❌ Disabled'}")
        
        if config['differential_privacy_enabled']:
            # Budget status
            budget = privacy_data['budget_status']
            budget_used_pct = budget['usage_percentage']
            
            # Create budget meter
            fig = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = budget_used_pct,
                title = {'text': "Privacy Budget Used (%)"},
                domain = {'x': [0, 1], 'y': [0, 1]},
                gauge = {
                    'axis': {'range': [None, 100]},
                    'bar': {'color': "darkred" if budget_used_pct > 80 else "orange" if budget_used_pct > 60 else "darkgreen"},
                    'steps': [
                        {'range': [0, 60], 'color': "lightgray"},
                        {'range': [60, 80], 'color': "yellow"},
                        {'range': [80, 100], 'color': "lightcoral"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 90
                    }
                }
            ))
            
            fig.update_layout(height=200, margin={"r":0,"t":40,"l":0,"b":0})
            st.plotly_chart(fig, use_container_width=True)
            
            # Budget details
            remaining = budget['remaining']
            st.markdown(f"**Remaining budget:** ε = {remaining:.1f}")
            
            if budget_used_pct > 80:
                st.warning("⚠️ Privacy budget nearly exhausted!")
            elif budget_used_pct > 60:
                st.info("ℹ️ Privacy budget moderately used")
        
        # Show what privacy protection means
        with st.expander("What does this mean?"):
            st.markdown("""
            **Small-cell Suppression:** Areas with fewer than the threshold number of cases are hidden to protect individual privacy.
            
            **Differential Privacy:** Mathematical noise is added to the data to prevent re-identification while preserving statistical utility.
            
            **Privacy Budget:** Tracks how much statistical privacy has been "spent" on queries. Lower remaining budget = stronger privacy protection.
            """)
    
    def render_crisis_simulation(self):
        """Render crisis simulation mode"""
        st.markdown("### 🚨 Crisis Simulation Mode")
        
        # Crisis configuration
        col1, col2 = st.columns(2)
        
        with col1:
            crisis_type = st.selectbox(
                "Crisis Type",
                options=["tb_outbreak", "clinic_closure", "supply_shortage"],
                format_func=lambda x: {
                    "tb_outbreak": "TB Outbreak",
                    "clinic_closure": "Clinic Closure",
                    "supply_shortage": "Supply Shortage"
                }.get(x, x)
            )
        
        with col2:
            duration_weeks = st.slider("Crisis Duration (weeks)", 1, 12, 4)
        
        if st.button("🚨 Simulate Crisis"):
            self._run_crisis_simulation(crisis_type, duration_weeks)
    
    def _run_crisis_simulation(self, crisis_type: str, duration_weeks: int):
        """Run crisis simulation"""
        try:
            wards_gdf = st.session_state.wards_gdf
            populations = {row.ward_id: row.population for _, row in wards_gdf.iterrows()}
            ward_ids = list(populations.keys())
            
            # Generate crisis data
            crisis_start = datetime.now() - timedelta(weeks=2)  # Crisis started 2 weeks ago
            
            crisis_data = self.health_generator.generate_crisis_scenario(
                ward_ids, crisis_start, duration_weeks, populations, crisis_type
            )
            
            st.success(f"Generated {len(crisis_data)} crisis scenario records")
            
            # Show impact visualization
            self._visualize_crisis_impact(crisis_data, crisis_type)
            
        except Exception as e:
            logger.error(f"Error running crisis simulation: {e}")
            st.error(f"Failed to run crisis simulation: {e}")
    
    def _visualize_crisis_impact(self, crisis_data: pd.DataFrame, crisis_type: str):
        """Visualize crisis impact on health indicators"""
        
        # Compare with normal data
        normal_data = st.session_state.health_indicators
        
        # Create comparison charts
        for indicator in crisis_data['indicator_type'].unique():
            fig = go.Figure()
            
            # Normal data
            normal_indicator = normal_data[normal_data['indicator_type'] == indicator]
            normal_avg = normal_indicator.groupby('period_start')['rate'].mean()
            
            fig.add_trace(go.Scatter(
                x=normal_avg.index,
                y=normal_avg.values,
                mode='lines',
                name='Normal Period',
                line=dict(color='blue')
            ))
            
            # Crisis data
            crisis_indicator = crisis_data[crisis_data['indicator_type'] == indicator]
            crisis_avg = crisis_indicator.groupby('period_start')['rate'].mean()
            
            fig.add_trace(go.Scatter(
                x=crisis_avg.index,
                y=crisis_avg.values,
                mode='lines',
                name=f'{crisis_type.replace("_", " ").title()} Impact',
                line=dict(color='red', dash='dash')
            ))
            
            fig.update_layout(
                title=f'{indicator.replace("_", " ").title()} - Crisis Impact',
                xaxis_title='Date',
                yaxis_title='Rate',
                height=300
            )
            
            st.plotly_chart(fig, use_container_width=True)