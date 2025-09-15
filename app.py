import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import random
from typing import Dict, List, Tuple
import time

# Configure page
st.set_page_config(
    page_title="AHRI Data Journey Now",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .alert-card {
        background-color: #fff3cd;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #ffc107;
    }
    .success-card {
        background-color: #d4edda;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #28a745;
    }
    .failure-card {
        background-color: #f8d7da;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #dc3545;
    }
</style>
""", unsafe_allow_html=True)

class AHRIDataGenerator:
    """Generate synthetic AHRI surveillance data for demonstration"""
    
    def __init__(self):
        self.clinics = [
            "Hlabisa Hospital", "Mtubatuba Clinic", "Sodwana Bay Clinic",
            "KwaMsane Clinic", "Nibela Clinic", "Dukuduku Clinic",
            "Mpukunyoni Clinic", "Bhekuzulu Clinic"
        ]
        self.sources = ["TIER.net", "NHLS Labs", "Hospital ADT", "Field Ops"]
        
    def generate_sla_data(self) -> pd.DataFrame:
        """Generate SLA tracking data"""
        data = []
        for source in self.sources:
            for clinic in self.clinics[:4]:  # Limit for demo
                # Simulate realistic patterns
                on_time_prob = 0.85 if source == "TIER.net" else 0.75
                status = "On Time" if random.random() < on_time_prob else random.choice(["Late", "Missed"])
                
                last_update = datetime.now() - timedelta(hours=random.randint(1, 48))
                delay_hours = 0 if status == "On Time" else random.randint(1, 24)
                
                data.append({
                    "source": source,
                    "clinic": clinic,
                    "status": status,
                    "last_update": last_update,
                    "delay_hours": delay_hours,
                    "expected_next": datetime.now() + timedelta(hours=random.randint(4, 8))
                })
        
        return pd.DataFrame(data)
    
    def generate_schema_drift_data(self) -> pd.DataFrame:
        """Generate schema validation and drift data"""
        data = []
        for source in self.sources:
            pass_rate = random.uniform(0.85, 0.98)
            soft_fail_rate = random.uniform(0.01, 0.10)
            hard_fail_rate = 1 - pass_rate - soft_fail_rate
            
            data.append({
                "source": source,
                "pass_rate": pass_rate,
                "soft_fail_rate": soft_fail_rate,
                "hard_fail_rate": hard_fail_rate,
                "top_failing_field": random.choice(["patient_id", "visit_date", "test_result", "clinic_code"])
            })
        
        return pd.DataFrame(data)
    
    def generate_linkage_data(self) -> Dict:
        """Generate record linkage status data"""
        return {
            "auto_linked_pct": random.uniform(0.75, 0.90),
            "ambiguous_pairs": random.randint(120, 350),
            "clerical_queue_size": random.randint(80, 200),
            "median_queue_age_hours": random.uniform(24, 72),
            "records_processed_today": random.randint(2500, 4200)
        }
    
    def generate_mrs_data(self) -> Dict:
        """Generate Mart Readiness Score data"""
        rows_added = random.randint(1200, 3500)
        threshold = 3000
        critical_sources_green = random.randint(6, 8)
        total_sources = 8
        hard_fails = random.randint(0, 2)
        
        mrs_score = (
            0.6 * min(rows_added / threshold, 1.0) +
            0.2 * (critical_sources_green / total_sources) +
            0.2 * (1 if hard_fails == 0 else 0)
        ) * 100
        
        return {
            "mrs_score": mrs_score,
            "rows_added_since_build": rows_added,
            "threshold": threshold,
            "critical_sources_green": critical_sources_green,
            "total_sources": total_sources,
            "hard_fails": hard_fails,
            "last_build_time": datetime.now() - timedelta(hours=random.randint(6, 18))
        }
    
    def generate_eta_forecast(self) -> Dict:
        """Generate ETA forecasting data"""
        base_eta_days = random.uniform(2.5, 7.2)
        confidence_interval = random.uniform(0.8, 2.1)
        
        return {
            "eta_days": base_eta_days,
            "confidence_lower": base_eta_days - confidence_interval,
            "confidence_upper": base_eta_days + confidence_interval,
            "next_snapshot_id": f"AHRI_2024_W{random.randint(35, 40)}",
            "forecast_accuracy_7d": random.uniform(0.82, 0.95)
        }
    
    def generate_action_cards(self) -> List[Dict]:
        """Generate prioritized action cards"""
        actions = [
            {
                "action": "Validate schema at Mtubatuba Clinic",
                "reason": "DQ soft-fails spiked; missed drop 18h",
                "eta_impact_days": -1.2,
                "effort": "S",
                "owner": "Data Engineer",
                "priority": 1
            },
            {
                "action": "Clerical-first 45 ambiguous pairs",
                "reason": "Queue age > 48h; auto-link rate dropped",
                "eta_impact_days": -0.8,
                "effort": "M",
                "owner": "Linkage Reviewer",
                "priority": 2
            },
            {
                "action": "Run incremental cascade mart",
                "reason": "MRS at 85%; 3.2K rows pending",
                "eta_impact_days": -2.1,
                "effort": "L",
                "owner": "Data Engineer",
                "priority": 3
            },
            {
                "action": "Investigate NHLS connectivity",
                "reason": "Lab drops consistently 4h late",
                "eta_impact_days": -0.5,
                "effort": "M",
                "owner": "System Admin",
                "priority": 4
            }
        ]
        
        return sorted(actions, key=lambda x: abs(x["eta_impact_days"]), reverse=True)

def render_kpi_strip(data_generator):
    """Render the main KPI strip"""
    st.markdown("### 📊 Data Journey Status")
    
    # Generate current data
    sla_data = data_generator.generate_sla_data()
    linkage_data = data_generator.generate_linkage_data()
    mrs_data = data_generator.generate_mrs_data()
    eta_data = data_generator.generate_eta_forecast()
    
    # KPI metrics
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        on_time_pct = (sla_data["status"] == "On Time").mean() * 100
        st.metric(
            "SLA On-Time %",
            f"{on_time_pct:.1f}%",
            delta=f"{random.uniform(-2.1, 1.8):.1f}%" if random.random() > 0.5 else None
        )
    
    with col2:
        queue_age = linkage_data["median_queue_age_hours"]
        st.metric(
            "Median Queue Age",
            f"{queue_age:.1f}h",
            delta=f"{random.uniform(-8, 4):.1f}h" if random.random() > 0.5 else None
        )
    
    with col3:
        mrs_score = mrs_data["mrs_score"]
        st.metric(
            "Mart Readiness",
            f"{mrs_score:.0f}/100",
            delta=f"{random.randint(-5, 8)}" if random.random() > 0.5 else None
        )
    
    with col4:
        eta_days = eta_data["eta_days"]
        st.metric(
            "ETA to Dataset",
            f"{eta_days:.1f} days",
            delta=f"{random.uniform(-1.2, 0.8):.1f}d" if random.random() > 0.5 else None
        )
    
    with col5:
        auto_linked = linkage_data["auto_linked_pct"] * 100
        st.metric(
            "Auto-Linked %",
            f"{auto_linked:.1f}%",
            delta=f"{random.uniform(-3, 2):.1f}%" if random.random() > 0.5 else None
        )

def render_sla_dashboard(data_generator):
    """Render SLA tracking dashboard"""
    st.markdown("### 🕐 SLA Tracking by Source")
    
    sla_data = data_generator.generate_sla_data()
    
    # Status overview
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Create status visualization
        status_summary = sla_data.groupby(["source", "status"]).size().unstack(fill_value=0)
        
        # Ensure all status columns exist
        for status in ["On Time", "Late", "Missed"]:
            if status not in status_summary.columns:
                status_summary[status] = 0
        
        # Reset index and select only existing columns
        status_df = status_summary.reset_index()
        available_statuses = [col for col in ["On Time", "Late", "Missed"] if col in status_df.columns]
        
        fig = px.bar(
            status_df,
            x="source",
            y=available_statuses,
            title="Drop Status by Source",
            color_discrete_map={"On Time": "#28a745", "Late": "#ffc107", "Missed": "#dc3545"}
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("#### Recent Alerts")
        late_sources = sla_data[sla_data["status"] != "On Time"]
        
        for _, row in late_sources.head(3).iterrows():
            status_class = "alert-card" if row["status"] == "Late" else "failure-card"
            st.markdown(f"""
            <div class="{status_class}">
                <strong>{row['source']}</strong><br>
                {row['clinic']}<br>
                {row['status']} ({row['delay_hours']:.0f}h delay)
            </div>
            """, unsafe_allow_html=True)

def render_schema_drift_dashboard(data_generator):
    """Render schema drift and DQ dashboard"""
    st.markdown("### 🔍 Schema Validation & Data Quality")
    
    schema_data = data_generator.generate_schema_drift_data()
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Schema validation rates
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            name='Pass',
            x=schema_data['source'],
            y=schema_data['pass_rate'] * 100,
            marker_color='#28a745'
        ))
        
        fig.add_trace(go.Bar(
            name='Soft Fail',
            x=schema_data['source'],
            y=schema_data['soft_fail_rate'] * 100,
            marker_color='#ffc107'
        ))
        
        fig.add_trace(go.Bar(
            name='Hard Fail',
            x=schema_data['source'],
            y=schema_data['hard_fail_rate'] * 100,
            marker_color='#dc3545'
        ))
        
        fig.update_layout(
            title='Validation Rates by Source',
            barmode='stack',
            yaxis_title='Percentage'
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("#### Top Failing Fields")
        for _, row in schema_data.iterrows():
            fail_rate = (row['soft_fail_rate'] + row['hard_fail_rate']) * 100
            color = "#dc3545" if fail_rate > 10 else "#ffc107" if fail_rate > 5 else "#28a745"
            
            st.markdown(f"""
            <div style="padding: 0.5rem; margin: 0.25rem 0; border-left: 4px solid {color}; background-color: #f8f9fa;">
                <strong>{row['source']}</strong><br>
                Field: {row['top_failing_field']}<br>
                Fail Rate: {fail_rate:.1f}%
            </div>
            """, unsafe_allow_html=True)

def render_linkage_monitoring(data_generator):
    """Render record linkage monitoring"""
    st.markdown("### 🔗 Record Linkage Status")
    
    linkage_data = data_generator.generate_linkage_data()
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("#### Linkage Performance")
        auto_linked_pct = linkage_data["auto_linked_pct"] * 100
        
        # Create gauge chart for auto-linkage rate
        fig = go.Figure(go.Indicator(
            mode = "gauge+number+delta",
            value = auto_linked_pct,
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': "Auto-Linked %"},
            delta = {'reference': 85},
            gauge = {
                'axis': {'range': [None, 100]},
                'bar': {'color': "darkblue"},
                'steps': [
                    {'range': [0, 70], 'color': "lightgray"},
                    {'range': [70, 85], 'color': "yellow"},
                    {'range': [85, 100], 'color': "lightgreen"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 90
                }
            }
        ))
        
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("#### Queue Status")
        st.metric("Ambiguous Pairs", f"{linkage_data['ambiguous_pairs']:,}")
        st.metric("Queue Size", f"{linkage_data['clerical_queue_size']:,}")
        st.metric("Median Age", f"{linkage_data['median_queue_age_hours']:.1f}h")
    
    with col3:
        st.markdown("#### Processing Volume")
        st.metric("Records Today", f"{linkage_data['records_processed_today']:,}")
        
        # Simple trend visualization
        trend_data = [random.randint(2000, 4500) for _ in range(7)]
        fig = px.line(
            x=[(datetime.now() - timedelta(days=6-i)).strftime("%m/%d") for i in range(7)],
            y=trend_data,
            title="7-Day Processing Volume"
        )
        fig.update_layout(height=200, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

def render_mrs_dashboard(data_generator):
    """Render Mart Readiness Score dashboard"""
    st.markdown("### 📈 Mart Readiness Score")
    
    mrs_data = data_generator.generate_mrs_data()
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        # MRS gauge
        fig = go.Figure(go.Indicator(
            mode = "gauge+number",
            value = mrs_data["mrs_score"],
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': "MRS Score"},
            gauge = {
                'axis': {'range': [None, 100]},
                'bar': {'color': "darkgreen"},
                'steps': [
                    {'range': [0, 50], 'color': "lightgray"},
                    {'range': [50, 80], 'color': "yellow"},
                    {'range': [80, 100], 'color': "lightgreen"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 85
                }
            }
        ))
        
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("#### MRS Components")
        
        # Component breakdown
        components = {
            "Rows Added vs Threshold": (mrs_data["rows_added_since_build"] / mrs_data["threshold"]) * 60,
            "Critical Sources Green": (mrs_data["critical_sources_green"] / mrs_data["total_sources"]) * 20,
            "No Hard Fails": 20 if mrs_data["hard_fails"] == 0 else 0
        }
        
        comp_df = pd.DataFrame(data=list(components.items()), columns=["Component", "Score"])
        
        fig = px.bar(
            comp_df,
            x="Score",
            y="Component",
            orientation='h',
            title="MRS Score Breakdown",
            color="Score",
            color_continuous_scale="Viridis"
        )
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
        
        # Additional details
        st.markdown(f"""
        **Details:**
        - Rows since build: {mrs_data['rows_added_since_build']:,}
        - Sources green: {mrs_data['critical_sources_green']}/{mrs_data['total_sources']}
        - Hard fails: {mrs_data['hard_fails']}
        - Last build: {mrs_data['last_build_time'].strftime('%Y-%m-%d %H:%M')}
        """)

def render_eta_forecast(data_generator):
    """Render ETA forecasting dashboard"""
    st.markdown("### ⏱️ ETA Forecasting")
    
    eta_data = data_generator.generate_eta_forecast()
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Next Dataset ETA")
        
        # ETA visualization with confidence interval
        eta_range = np.arange(0, 10, 0.1)
        eta_prob = np.exp(-0.5 * ((eta_range - eta_data["eta_days"]) / 1.2) ** 2)
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=eta_range,
            y=eta_prob,
            mode='lines',
            fill='tozeroy',
            name='ETA Probability',
            line=dict(color='blue')
        ))
        
        fig.add_vline(
            x=eta_data["eta_days"],
            line_dash="dash",
            line_color="red",
            annotation_text=f"ETA: {eta_data['eta_days']:.1f}d"
        )
        
        fig.add_vrect(
            x0=eta_data["confidence_lower"],
            x1=eta_data["confidence_upper"],
            fillcolor="yellow",
            opacity=0.3,
            line_width=0,
            annotation_text="95% CI"
        )
        
        fig.update_layout(
            title="ETA Distribution",
            xaxis_title="Days",
            yaxis_title="Probability Density",
            height=300
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("#### Forecast Details")
        
        st.markdown(f"""
        <div class="metric-card">
            <h4>Next Snapshot: {eta_data['next_snapshot_id']}</h4>
            <p><strong>Expected ETA:</strong> {eta_data['eta_days']:.1f} days</p>
            <p><strong>Confidence Interval:</strong> {eta_data['confidence_lower']:.1f} - {eta_data['confidence_upper']:.1f} days</p>
            <p><strong>7-day Accuracy:</strong> {eta_data['forecast_accuracy_7d']:.1%}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Historical accuracy
        accuracy_data = [random.uniform(0.75, 0.95) for _ in range(14)]
        dates = [(datetime.now() - timedelta(days=13-i)).strftime("%m/%d") for i in range(14)]
        
        fig = px.line(
            x=dates,
            y=accuracy_data,
            title="14-Day Forecast Accuracy",
            labels={'x': 'Date', 'y': 'Accuracy'}
        )
        fig.update_layout(height=200)
        st.plotly_chart(fig, use_container_width=True)

def render_action_cards(data_generator):
    """Render prioritized action cards"""
    st.markdown("### 🎯 Action Cards (Ranked by Impact)")
    
    actions = data_generator.generate_action_cards()
    
    for i, action in enumerate(actions):
        # Determine card style based on priority
        if i == 0:
            card_class = "failure-card"
            priority_text = "🔥 HIGH PRIORITY"
        elif i == 1:
            card_class = "alert-card"
            priority_text = "⚠️ MEDIUM PRIORITY"
        else:
            card_class = "metric-card"
            priority_text = "📋 NORMAL"
        
        st.markdown(f"""
        <div class="{card_class}">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <h4>{action['action']}</h4>
                    <p><strong>Why now:</strong> {action['reason']}</p>
                    <p><strong>Impact:</strong> {action['eta_impact_days']:+.1f} days ETA | 
                       <strong>Effort:</strong> {action['effort']} | 
                       <strong>Owner:</strong> {action['owner']}</p>
                </div>
                <div style="text-align: right;">
                    <strong>{priority_text}</strong><br>
                    <span style="font-size: 24px;">{action['eta_impact_days']:+.1f}d</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)

def main():
    """Main application"""
    
    # Dashboard mode selection
    dashboard_mode = st.sidebar.selectbox(
        "🔬 AHRI Dashboard Mode",
        options=["Data Journey Now", "Population Signals", "Crisis Simulation"],
        help="Switch between operational monitoring and public health indicators"
    )
    
    if dashboard_mode == "Data Journey Now":
        render_phase1_dashboard()
    elif dashboard_mode == "Population Signals":
        render_phase2_dashboard()
    elif dashboard_mode == "Crisis Simulation":
        render_crisis_dashboard()

def render_phase1_dashboard():
    """Render Phase 1 - Data Journey Now dashboard"""
    st.title("🔬 AHRI Data Journey Now - Phase 1")
    st.markdown("**Real-time operational dashboard for HIV/TB surveillance data pipeline monitoring**")
    
    # Initialize data generator
    if 'data_generator' not in st.session_state:
        st.session_state.data_generator = AHRIDataGenerator()
    
    data_generator = st.session_state.data_generator
    
    # Sidebar controls
    st.sidebar.title("Dashboard Controls")
    auto_refresh = st.sidebar.checkbox("Auto-refresh (5 min)", value=True)
    
    if st.sidebar.button("🔄 Refresh Data Now"):
        st.session_state.data_generator = AHRIDataGenerator()
        st.rerun()
    
    # Last updated timestamp
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
    st.sidebar.markdown(f"**Last updated:** {current_time}")
    
    # Main dashboard sections
    render_kpi_strip(data_generator)
    
    st.markdown("---")
    
    # Create tabs for different dashboard sections
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 SLA Tracking", 
        "🔍 Schema & DQ", 
        "🔗 Record Linkage", 
        "📈 Mart Readiness", 
        "⏱️ ETA Forecast", 
        "🎯 Action Cards"
    ])
    
    with tab1:
        render_sla_dashboard(data_generator)
    
    with tab2:
        render_schema_drift_dashboard(data_generator)
    
    with tab3:
        render_linkage_monitoring(data_generator)
    
    with tab4:
        render_mrs_dashboard(data_generator)
    
    with tab5:
        render_eta_forecast(data_generator)
    
    with tab6:
        render_action_cards(data_generator)
    
    # Auto-refresh functionality
    if auto_refresh:
        time.sleep(300)  # 5 minutes
        st.rerun()

def render_phase2_dashboard():
    """Render Phase 2 - Population Signals dashboard"""
    try:
        from phase2_integration import Phase2Dashboard
        
        st.title("🌍 AHRI Population Signals - Phase 2")
        st.markdown("**Privacy-protected population health indicators with geographic visualization**")
        
        # Initialize Phase 2 dashboard
        if 'phase2_dashboard' not in st.session_state:
            with st.spinner("Initializing privacy-protected health indicators..."):
                st.session_state.phase2_dashboard = Phase2Dashboard()
        
        phase2_dashboard = st.session_state.phase2_dashboard
        
        # Render the population signals dashboard
        phase2_dashboard.render_population_signals_dashboard()
        
        # Add refresh button
        if st.sidebar.button("🔄 Refresh Health Data"):
            # Clear cached data to force refresh
            for key in ['health_indicators', 'protected_indicators']:
                if key in st.session_state:
                    del st.session_state[key]
            # Regenerate health indicators
            st.session_state.phase2_dashboard._generate_health_indicators()
            st.rerun()
        
    except ImportError as e:
        st.error(f"Failed to load Phase 2 components: {e}")
        st.info("Phase 2 features are under development. Please use 'Data Journey Now' mode.")
    except Exception as e:
        st.error(f"Error in Phase 2 dashboard: {e}")
        st.info("Please switch to 'Data Journey Now' mode or refresh the page.")

def render_crisis_dashboard():
    """Render Crisis Simulation dashboard"""
    try:
        from phase2_integration import Phase2Dashboard
        
        st.title("🚨 AHRI Crisis Simulation")
        st.markdown("**Simulate health crises and monitor surveillance system response**")
        
        # Initialize Phase 2 dashboard if needed
        if 'phase2_dashboard' not in st.session_state:
            with st.spinner("Initializing crisis simulation..."):
                st.session_state.phase2_dashboard = Phase2Dashboard()
        
        phase2_dashboard = st.session_state.phase2_dashboard
        
        # Render crisis simulation
        phase2_dashboard.render_crisis_simulation()
        
    except ImportError as e:
        st.error(f"Failed to load crisis simulation: {e}")
        st.info("Crisis simulation requires Phase 2 components. Please use 'Data Journey Now' mode.")
    except Exception as e:
        st.error(f"Error in crisis simulation: {e}")
        st.info("Please switch to 'Data Journey Now' mode or refresh the page.")

if __name__ == "__main__":
    main()