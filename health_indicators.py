"""
Population health indicators for AHRI surveillance dashboard
Generates realistic HIV testing coverage, viral load suppression, TB notifications
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import random
from dataclasses import dataclass
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class HealthIndicatorConfig:
    """Configuration for health indicator generation"""
    
    # HIV Testing Coverage parameters
    hiv_testing_baseline_coverage: float = 0.75  # 75% baseline coverage
    hiv_testing_seasonal_variation: float = 0.15  # ±15% seasonal variation
    hiv_testing_trend: float = 0.02  # 2% annual improvement
    
    # Viral Load Suppression parameters  
    vl_suppression_baseline: float = 0.85  # 85% baseline suppression
    vl_suppression_variation: float = 0.10  # ±10% variation
    vl_suppression_trend: float = 0.01  # 1% annual improvement
    
    # TB Notification parameters
    tb_incidence_per_100k: float = 800  # 800 per 100,000 baseline
    tb_seasonal_peak_months: List[int] = None  # [6, 7, 8] for winter peak
    tb_detection_rate: float = 0.70  # 70% of TB cases detected
    
    def __post_init__(self):
        if self.tb_seasonal_peak_months is None:
            self.tb_seasonal_peak_months = [6, 7, 8]  # Winter months (June-August)

class PopulationHealthDataGenerator:
    """Generate realistic population health indicators for AHRI surveillance"""
    
    def __init__(self, config: HealthIndicatorConfig = None):
        self.config = config or HealthIndicatorConfig()
        
        # Ward-specific characteristics (higher risk areas have different baseline rates)
        self.ward_risk_profiles = {
            1: {'risk_level': 'high', 'hiv_prevalence': 0.35, 'tb_multiplier': 1.3},
            2: {'risk_level': 'high', 'hiv_prevalence': 0.32, 'tb_multiplier': 1.2},
            3: {'risk_level': 'medium', 'hiv_prevalence': 0.28, 'tb_multiplier': 1.0},
            4: {'risk_level': 'medium', 'hiv_prevalence': 0.25, 'tb_multiplier': 0.9},
            5: {'risk_level': 'low', 'hiv_prevalence': 0.22, 'tb_multiplier': 0.8},
            6: {'risk_level': 'medium', 'hiv_prevalence': 0.30, 'tb_multiplier': 1.1},
            7: {'risk_level': 'high', 'hiv_prevalence': 0.33, 'tb_multiplier': 1.25},
            8: {'risk_level': 'low', 'hiv_prevalence': 0.20, 'tb_multiplier': 0.7},
            9: {'risk_level': 'medium', 'hiv_prevalence': 0.27, 'tb_multiplier': 0.95},
            10: {'risk_level': 'high', 'hiv_prevalence': 0.31, 'tb_multiplier': 1.15},
            11: {'risk_level': 'medium', 'hiv_prevalence': 0.26, 'tb_multiplier': 0.85},
            12: {'risk_level': 'low', 'hiv_prevalence': 0.18, 'tb_multiplier': 0.6}
        }
    
    def generate_hiv_testing_coverage(self, ward_ids: List[int], 
                                     start_date: datetime, 
                                     end_date: datetime,
                                     populations: Dict[int, int]) -> pd.DataFrame:
        """Generate HIV testing coverage data by ward and week"""
        
        data = []
        current_date = start_date
        
        while current_date <= end_date:
            week_start = current_date
            week_end = current_date + timedelta(days=6)
            
            for ward_id in ward_ids:
                # Get ward characteristics
                ward_profile = self.ward_risk_profiles.get(ward_id, 
                    {'risk_level': 'medium', 'hiv_prevalence': 0.25, 'tb_multiplier': 1.0})
                
                # Calculate base coverage adjusted for ward risk
                base_coverage = self.config.hiv_testing_baseline_coverage
                if ward_profile['risk_level'] == 'high':
                    base_coverage *= 1.1  # Higher coverage in high-risk areas
                elif ward_profile['risk_level'] == 'low':
                    base_coverage *= 0.9  # Lower coverage in low-risk areas
                
                # Add seasonal variation (peak in winter months)
                month = current_date.month
                if month in [6, 7, 8]:  # Winter peak
                    seasonal_factor = 1 + self.config.hiv_testing_seasonal_variation
                elif month in [12, 1, 2]:  # Summer low
                    seasonal_factor = 1 - self.config.hiv_testing_seasonal_variation
                else:
                    seasonal_factor = 1.0
                
                # Add trend (gradual improvement over time)
                years_since_baseline = (current_date.year - 2023)
                trend_factor = 1 + (self.config.hiv_testing_trend * years_since_baseline)
                
                # Calculate final coverage rate
                coverage_rate = base_coverage * seasonal_factor * trend_factor
                coverage_rate = np.clip(coverage_rate, 0.1, 0.95)  # Keep within reasonable bounds
                
                # Add random noise
                noise = random.uniform(-0.05, 0.05)
                coverage_rate += noise
                coverage_rate = np.clip(coverage_rate, 0.0, 1.0)
                
                # Calculate population eligible for testing (adults aged 15+)
                total_population = populations.get(ward_id, 5000)
                eligible_population = int(total_population * 0.65)  # ~65% are adults 15+
                
                # Calculate number tested
                num_tested = int(eligible_population * coverage_rate)
                
                # Add some randomness to simulate real-world variation
                num_tested += random.randint(-20, 20)
                num_tested = max(0, min(num_tested, eligible_population))
                
                data.append({
                    'ward_id': ward_id,
                    'indicator_type': 'hiv_testing_coverage',
                    'period_start': week_start.date(),
                    'period_end': week_end.date(),
                    'numerator': num_tested,
                    'denominator': eligible_population,
                    'rate': num_tested / eligible_population if eligible_population > 0 else 0,
                    'ward_risk_level': ward_profile['risk_level']
                })
            
            current_date += timedelta(days=7)  # Move to next week
        
        return pd.DataFrame(data)
    
    def generate_viral_load_suppression(self, ward_ids: List[int],
                                       start_date: datetime,
                                       end_date: datetime,
                                       populations: Dict[int, int]) -> pd.DataFrame:
        """Generate viral load suppression data by ward and month"""
        
        data = []
        current_date = start_date.replace(day=1)  # Start at beginning of month
        
        while current_date <= end_date:
            # Calculate month end
            if current_date.month == 12:
                month_end = current_date.replace(year=current_date.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                month_end = current_date.replace(month=current_date.month + 1, day=1) - timedelta(days=1)
            
            for ward_id in ward_ids:
                ward_profile = self.ward_risk_profiles.get(ward_id,
                    {'risk_level': 'medium', 'hiv_prevalence': 0.25, 'tb_multiplier': 1.0})
                
                # Base suppression rate
                base_suppression = self.config.vl_suppression_baseline
                
                # Adjust for ward characteristics
                if ward_profile['risk_level'] == 'high':
                    base_suppression *= 0.95  # Slightly lower suppression in high-risk areas
                elif ward_profile['risk_level'] == 'low':
                    base_suppression *= 1.05  # Higher suppression in low-risk areas
                
                # Add seasonal variation (lower in winter due to clinic access issues)
                month = current_date.month
                if month in [6, 7, 8]:  # Winter months
                    seasonal_factor = 0.95
                else:
                    seasonal_factor = 1.0
                
                # Add trend
                years_since_baseline = (current_date.year - 2023)
                trend_factor = 1 + (self.config.vl_suppression_trend * years_since_baseline)
                
                # Calculate final suppression rate
                suppression_rate = base_suppression * seasonal_factor * trend_factor
                suppression_rate = np.clip(suppression_rate, 0.5, 0.98)
                
                # Add random noise
                noise = random.uniform(-0.05, 0.05)
                suppression_rate += noise
                suppression_rate = np.clip(suppression_rate, 0.0, 1.0)
                
                # Calculate number on ART
                total_population = populations.get(ward_id, 5000)
                hiv_positive = int(total_population * ward_profile['hiv_prevalence'])
                on_art = int(hiv_positive * 0.85)  # ~85% of HIV+ people are on ART
                
                # Calculate VL tests due (not everyone gets tested every month)
                vl_tests_due = int(on_art * 0.8)  # ~80% have VL due in any given month
                
                # Calculate suppressed
                vl_suppressed = int(vl_tests_due * suppression_rate)
                
                # Add randomness
                vl_suppressed += random.randint(-5, 5)
                vl_suppressed = max(0, min(vl_suppressed, vl_tests_due))
                
                data.append({
                    'ward_id': ward_id,
                    'indicator_type': 'viral_load_suppression',
                    'period_start': current_date.date(),
                    'period_end': month_end.date(),
                    'numerator': vl_suppressed,
                    'denominator': vl_tests_due,
                    'rate': vl_suppressed / vl_tests_due if vl_tests_due > 0 else 0,
                    'ward_risk_level': ward_profile['risk_level']
                })
            
            # Move to next month
            if current_date.month == 12:
                current_date = current_date.replace(year=current_date.year + 1, month=1)
            else:
                current_date = current_date.replace(month=current_date.month + 1)
        
        return pd.DataFrame(data)
    
    def generate_tb_notifications(self, ward_ids: List[int],
                                 start_date: datetime,
                                 end_date: datetime,
                                 populations: Dict[int, int]) -> pd.DataFrame:
        """Generate TB notification data by ward and week"""
        
        data = []
        current_date = start_date
        
        while current_date <= end_date:
            week_start = current_date
            week_end = current_date + timedelta(days=6)
            
            for ward_id in ward_ids:
                ward_profile = self.ward_risk_profiles.get(ward_id,
                    {'risk_level': 'medium', 'hiv_prevalence': 0.25, 'tb_multiplier': 1.0})
                
                # Base TB incidence
                base_incidence = self.config.tb_incidence_per_100k * ward_profile['tb_multiplier']
                
                # Seasonal variation (peak in winter)
                month = current_date.month
                if month in self.config.tb_seasonal_peak_months:
                    seasonal_factor = 1.3  # 30% increase in winter
                elif month in [12, 1, 2]:  # Summer low
                    seasonal_factor = 0.7  # 30% decrease in summer
                else:
                    seasonal_factor = 1.0
                
                # Calculate weekly incidence
                weekly_incidence = (base_incidence / 100000) * seasonal_factor / 52  # Per week
                
                # Calculate expected cases
                total_population = populations.get(ward_id, 5000)
                expected_cases = total_population * weekly_incidence
                
                # Apply detection rate
                detected_cases = expected_cases * self.config.tb_detection_rate
                
                # Add Poisson randomness (TB cases are count data)
                if detected_cases > 0:
                    actual_cases = np.random.poisson(detected_cases)
                else:
                    actual_cases = 0
                
                # TB notification rate (cases per 100k population per week)
                notification_rate = (actual_cases / total_population) * 100000 if total_population > 0 else 0
                
                data.append({
                    'ward_id': ward_id,
                    'indicator_type': 'tb_notifications',
                    'period_start': week_start.date(),
                    'period_end': week_end.date(),
                    'numerator': actual_cases,
                    'denominator': total_population,
                    'rate': notification_rate,
                    'ward_risk_level': ward_profile['risk_level']
                })
            
            current_date += timedelta(days=7)  # Move to next week
        
        return pd.DataFrame(data)
    
    def generate_all_indicators(self, ward_ids: List[int],
                               start_date: datetime,
                               end_date: datetime,
                               populations: Dict[int, int]) -> pd.DataFrame:
        """Generate all health indicators"""
        
        logger.info(f"Generating health indicators for {len(ward_ids)} wards from {start_date} to {end_date}")
        
        # Generate each indicator type
        hiv_testing = self.generate_hiv_testing_coverage(ward_ids, start_date, end_date, populations)
        vl_suppression = self.generate_viral_load_suppression(ward_ids, start_date, end_date, populations)
        tb_notifications = self.generate_tb_notifications(ward_ids, start_date, end_date, populations)
        
        # Combine all indicators
        all_indicators = pd.concat([hiv_testing, vl_suppression, tb_notifications], ignore_index=True)
        
        # Add metadata
        all_indicators['created_at'] = datetime.now()
        
        logger.info(f"Generated {len(all_indicators)} health indicator records")
        
        return all_indicators
    
    def generate_crisis_scenario(self, ward_ids: List[int],
                                crisis_start: datetime,
                                crisis_duration_weeks: int,
                                populations: Dict[int, int],
                                crisis_type: str = "tb_outbreak") -> pd.DataFrame:
        """Generate health indicators during a crisis scenario"""
        
        logger.info(f"Generating {crisis_type} crisis scenario starting {crisis_start}")
        
        crisis_end = crisis_start + timedelta(weeks=crisis_duration_weeks)
        
        if crisis_type == "tb_outbreak":
            # Simulate TB outbreak with increased incidence
            crisis_config = HealthIndicatorConfig(
                tb_incidence_per_100k=1500,  # Double the normal rate
                tb_detection_rate=0.50,  # Lower detection due to overwhelmed system
                hiv_testing_baseline_coverage=0.60,  # Reduced testing due to resource reallocation
                vl_suppression_baseline=0.80  # Reduced suppression due to disrupted care
            )
        else:
            # Default crisis configuration
            crisis_config = self.config
        
        # Generate data with crisis parameters
        generator = PopulationHealthDataGenerator(crisis_config)
        crisis_data = generator.generate_all_indicators(ward_ids, crisis_start, crisis_end, populations)
        
        # Mark as crisis data
        crisis_data['crisis_scenario'] = crisis_type
        crisis_data['crisis_week'] = ((pd.to_datetime(crisis_data['period_start']) - crisis_start).dt.days // 7) + 1
        
        return crisis_data

class HealthIndicatorAnalyzer:
    """Analyze health indicator trends and patterns"""
    
    @staticmethod
    def calculate_trend(data: pd.DataFrame, indicator_type: str, ward_id: int = None) -> Dict:
        """Calculate trend statistics for an indicator"""
        
        # Filter data
        filtered_data = data[data['indicator_type'] == indicator_type].copy()
        if ward_id:
            filtered_data = filtered_data[filtered_data['ward_id'] == ward_id]
        
        if len(filtered_data) < 3:
            return {'trend': 'insufficient_data', 'change_rate': 0, 'confidence': 'low'}
        
        # Sort by date
        filtered_data = filtered_data.sort_values('period_start')
        
        # Calculate linear trend
        x = np.arange(len(filtered_data))
        y = filtered_data['rate'].values
        
        # Simple linear regression
        if len(x) > 1:
            slope, intercept = np.polyfit(x, y, 1)
            
            # Calculate trend direction and magnitude
            total_change = slope * (len(x) - 1)
            percent_change = (total_change / y[0]) * 100 if y[0] != 0 else 0
            
            if abs(percent_change) < 2:
                trend = 'stable'
            elif percent_change > 0:
                trend = 'increasing'
            else:
                trend = 'decreasing'
            
            # Calculate confidence based on R²
            correlation = np.corrcoef(x, y)[0, 1]
            r_squared = correlation ** 2
            
            if r_squared > 0.7:
                confidence = 'high'
            elif r_squared > 0.4:
                confidence = 'medium'
            else:
                confidence = 'low'
            
            return {
                'trend': trend,
                'change_rate': percent_change,
                'confidence': confidence,
                'r_squared': r_squared,
                'slope': slope
            }
        
        return {'trend': 'stable', 'change_rate': 0, 'confidence': 'low'}
    
    @staticmethod
    def detect_anomalies(data: pd.DataFrame, indicator_type: str, 
                        threshold_std: float = 2.0) -> pd.DataFrame:
        """Detect anomalous values in health indicators"""
        
        filtered_data = data[data['indicator_type'] == indicator_type].copy()
        
        if len(filtered_data) < 10:
            filtered_data['anomaly'] = False
            return filtered_data
        
        # Calculate rolling statistics
        filtered_data = filtered_data.sort_values(['ward_id', 'period_start'])
        filtered_data['rolling_mean'] = filtered_data.groupby('ward_id')['rate'].rolling(window=4).mean().values
        filtered_data['rolling_std'] = filtered_data.groupby('ward_id')['rate'].rolling(window=4).std().values
        
        # Detect anomalies
        filtered_data['z_score'] = np.abs(
            (filtered_data['rate'] - filtered_data['rolling_mean']) / filtered_data['rolling_std']
        )
        filtered_data['anomaly'] = filtered_data['z_score'] > threshold_std
        
        return filtered_data
    
    @staticmethod
    def generate_summary_report(data: pd.DataFrame) -> Dict:
        """Generate summary report for all health indicators"""
        
        report = {
            'summary_date': datetime.now().isoformat(),
            'indicators': {}
        }
        
        for indicator_type in data['indicator_type'].unique():
            indicator_data = data[data['indicator_type'] == indicator_type]
            
            latest_data = indicator_data.sort_values('period_start').tail(len(indicator_data['ward_id'].unique()))
            
            report['indicators'][indicator_type] = {
                'total_records': len(indicator_data),
                'latest_period': indicator_data['period_start'].max().isoformat(),
                'wards_covered': indicator_data['ward_id'].nunique(),
                'average_rate': float(latest_data['rate'].mean()),
                'rate_range': [float(latest_data['rate'].min()), float(latest_data['rate'].max())],
                'trend': HealthIndicatorAnalyzer.calculate_trend(data, indicator_type)
            }
        
        return report