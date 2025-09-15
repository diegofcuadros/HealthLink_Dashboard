# AHRI Surveillance Data Journey Now Dashboard

## Overview
This document outlines the technical requirements for Phase 1 of the AHRI surveillance "Data Journey Now" operational dashboard. Based on the comprehensive technical architecture documentation provided, this system will monitor the HIV/TB surveillance data pipeline health, track SLAs, and provide ETA forecasting for researcher datasets.

## System Architecture Review

### Data Sources Integration
The AHRI surveillance system integrates multiple critical data streams:
- **TIER.net clinics**: HIV treatment records, ART visits, laboratory results
- **NHLS labs**: TB diagnostics (GeneXpert MTB/RIF), HIV viral loads, CD4 counts  
- **Hospital admissions**: Inpatient data with ICD-10 diagnoses
- **Field operations**: Household surveys, demographic data, mobile clinic results

### Key Technical Requirements Identified

#### 1. Data Pipeline Monitoring
- **Ingestion SLAs**: Track on-time/late/missed file drops by source and clinic
- **Schema Drift Detection**: Monitor pass/soft-fail/hard-fail rates with top failing checks
- **Record Linkage Status**: Track auto-linked percentages, ambiguous pairs, clerical queue metrics

#### 2. Operational Metrics
- **Mart Readiness Score (MRS)**: 0-100 scale combining data freshness, source availability, and quality
- **ETA Forecasting**: Predict time-to-researcher datasets with confidence intervals
- **Action Cards**: Ranked recommendations by ETA impact for clearing bottlenecks

#### 3. Dashboard Views
- **Data Journey Now**: Internal operational console for data engineers
- **Population Signals**: Safe, aggregated public health indicators
- **Researcher Status Board**: Dataset availability and version tracking

### Privacy & Security Considerations
- Small-cell suppression for counts < 10
- Optional differential privacy with budget tracking
- No row-level PII in operational aggregates
- Automated disclosure control for public-facing metrics

### Technical Stack Specifications
- **Backend**: Python with pandas, numpy for data processing
- **Dashboard**: Streamlit framework for rapid deployment
- **Visualization**: Plotly for interactive charts and sparklines  
- **Data Storage**: SQLite for operational metrics storage
- **Simulation**: Custom generators for realistic micro-batch patterns
- **Forecasting**: Scikit-learn for ETA prediction models

## Implementation Phases

### Phase 1: Core Operational Dashboard (8-10 weeks)
**Weeks 1-2: Foundations**
- Lock geography (wards/H3) and indicator definitions
- Implement synthetic micro-batch data generation
- Set up schema validation and SLA tracking

**Weeks 3-4: Operations Engine**  
- Build SLA monitoring, schema drift detection
- Implement Mart Readiness Score calculation
- Develop ETA forecasting models

**Weeks 5-6: Dashboard Implementation**
- Create Data Journey Now operational view
- Build KPI strips, trend sparklines, action cards
- Implement real-time update mechanisms

**Weeks 7-8: Polish & Integration**
- Add alerting for late drops and queue buildup
- Optimize performance and caching
- Create operational runbooks

**Weeks 9-10: Demo Readiness**
- End-to-end testing with synthetic data
- Performance optimization
- Documentation and handover materials

## Success Criteria
- ✅ Synthetic data generation matching AHRI patterns (3-6 updates/day)
- ✅ Real-time SLA tracking with ≥95% on-time detection
- ✅ Schema validation with drift detection and DQ scoring
- ✅ Record linkage monitoring with queue age tracking
- ✅ MRS calculation with dependency visualization
- ✅ ETA forecasting with <1 day median error
- ✅ Action cards ranked by ETA impact
- ✅ Professional dashboard with sub-5 minute updates

## Next Steps
Awaiting user confirmation to proceed with implementation. The foundation is established for building a comprehensive operational dashboard that addresses AHRI's critical need for real-time surveillance system monitoring and bottleneck identification.

## Key Files to be Generated
- Streamlit configuration and main application
- Synthetic data generators for all feed types  
- SLA tracking and schema validation modules
- ETA forecasting and MRS calculation engines
- Dashboard components and visualization layers
- Action card ranking and recommendation system

This implementation will provide AHRI with unprecedented visibility into their surveillance data pipeline, enabling proactive management of bottlenecks and reliable dataset delivery timelines for researchers.
