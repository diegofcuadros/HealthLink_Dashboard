# AHRI Surveillance Data Journey Now Dashboard

## Overview

This is a prototype operational dashboard for the AHRI (Africa Health Research Institute) surveillance system. The dashboard provides real-time monitoring of data pipeline health and population health indicators across multiple data sources including HIV treatment records, TB diagnostics, hospital admissions, and field operations. The system is designed to minimize time-to-researcher by making data bottlenecks visible and actionable while providing safe, aggregated public health metrics.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Core Design Philosophy
The system follows a micro-batch processing pattern with 3-6 updates per day, emphasizing operational transparency and researcher productivity. The architecture separates operational telemetry from public-facing health indicators with strict privacy controls.

### Frontend Architecture
- **Framework**: Streamlit for rapid prototyping and deployment
- **Visualization**: Plotly for interactive charts, sparklines, and real-time metrics
- **UI Components**: Custom CSS for metric cards, alert systems, and status indicators
- **Layout**: Wide layout with expandable sidebar for filtering and navigation

### Backend Architecture
- **Data Processing**: Python with pandas/numpy for data manipulation and aggregation
- **Simulation Layer**: Custom data generators for realistic micro-batch patterns during development
- **Event Logging**: Comprehensive tracking of file ingestion, schema validation, and data quality checks
- **ETA Forecasting**: Scikit-learn models for predicting dataset availability timelines

### Data Pipeline Design
The system processes data through four distinct stages:
1. **Landing & Staging**: Object store with schema validation and data quality checks
2. **Operational Store**: Event logging and area×time aggregates (no PII)
3. **Indicator Engine**: Computation of operational metrics and population signals
4. **Privacy Layer**: Small-cell suppression and optional differential privacy

### Privacy and Security Framework
- **Small-cell Suppression**: Automatic suppression for counts < 10
- **Secondary Suppression**: Additional protection against back-calculation
- **Differential Privacy**: Optional with configurable privacy budgets
- **PII Isolation**: No row-level personally identifiable information in operational aggregates
- **Disclosure Control**: Automated review for public-facing metrics

### Key Operational Metrics
- **Mart Readiness Score (MRS)**: 0-100 scale combining data freshness, source availability, and quality
- **Ingestion SLAs**: Tracking on-time/late/missed file drops by source and clinic
- **Schema Drift Detection**: Pass/soft-fail/hard-fail rates with top failing checks
- **Record Linkage Status**: Auto-linked percentages, ambiguous pairs, clerical queue metrics
- **Action Cards**: Ranked recommendations by ETA impact for clearing bottlenecks

## External Dependencies

### Data Sources
- **TIER.net**: HIV treatment records, ART visits, laboratory results (CSV/JSON micro-batches)
- **NHLS Labs**: TB diagnostics (GeneXpert MTB/RIF), HIV viral loads, CD4 counts
- **Hospital Systems**: Inpatient data with ICD-10 diagnoses via ADT/EPR
- **Field Operations**: Household surveys, demographic data, mobile clinic telemetry

### Technology Stack
- **Streamlit**: Web application framework for dashboard interface
- **Plotly**: Interactive visualization library for charts and graphs
- **Pandas/NumPy**: Data manipulation and numerical computing
- **Scikit-learn**: Machine learning for ETA prediction models
- **SQLite**: Lightweight database for operational metrics storage (prototype phase)

### Geographic and Temporal Framework
- **Spatial Resolution**: Ward-level or H3 hexagonal grid system
- **Temporal Buckets**: Weekly for most indicators, monthly for complex metrics like viral load suppression
- **Update Frequency**: 3-6 times per day for operational metrics
- **Forecasting**: Confidence intervals for dataset availability predictions

### Future Integrations
- **PostgreSQL + PostGIS**: Production database for spatial data and complex queries
- **Object Storage**: Cloud-based landing zone for micro-batch file drops
- **Differential Privacy Libraries**: For enhanced privacy protection in production