"""
Privacy protection utilities for AHRI surveillance dashboard
Implements small-cell suppression, differential privacy, and privacy budget tracking
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Union
import logging
from datetime import datetime, timedelta
from dataclasses import dataclass
import hashlib

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class PrivacyConfig:
    """Configuration for privacy protection mechanisms"""
    small_cell_threshold: int = 10
    enable_secondary_suppression: bool = True
    enable_differential_privacy: bool = False
    epsilon_per_indicator: float = 0.5
    epsilon_per_week: float = 1.0
    max_privacy_budget: float = 10.0

class PrivacyBudgetTracker:
    """Track and manage differential privacy budget consumption"""
    
    def __init__(self, max_budget: float = 10.0):
        self.max_budget = max_budget
        self.consumption_log = []
        self.current_consumption = 0.0
        
    def can_spend(self, epsilon: float) -> bool:
        """Check if we can spend the requested privacy budget"""
        return (self.current_consumption + epsilon) <= self.max_budget
    
    def spend_budget(self, indicator: str, epsilon: float, timestamp: datetime = None) -> bool:
        """Spend privacy budget for an indicator query"""
        if timestamp is None:
            timestamp = datetime.now()
            
        if not self.can_spend(epsilon):
            logger.warning(f"Insufficient privacy budget. Requested: {epsilon}, Available: {self.remaining_budget()}")
            return False
        
        self.consumption_log.append({
            'indicator': indicator,
            'epsilon': epsilon,
            'timestamp': timestamp,
            'cumulative': self.current_consumption + epsilon
        })
        
        self.current_consumption += epsilon
        logger.info(f"Privacy budget spent: {epsilon} for {indicator}. Remaining: {self.remaining_budget():.2f}")
        return True
    
    def remaining_budget(self) -> float:
        """Get remaining privacy budget"""
        return max(0, self.max_budget - self.current_consumption)
    
    def get_consumption_summary(self) -> Dict:
        """Get summary of privacy budget consumption"""
        consumption_by_indicator = {}
        for entry in self.consumption_log:
            indicator = entry['indicator']
            if indicator not in consumption_by_indicator:
                consumption_by_indicator[indicator] = 0
            consumption_by_indicator[indicator] += entry['epsilon']
        
        return {
            'total_consumed': self.current_consumption,
            'remaining': self.remaining_budget(),
            'usage_percentage': (self.current_consumption / self.max_budget) * 100,
            'by_indicator': consumption_by_indicator,
            'last_updated': datetime.now()
        }
    
    def reset_budget(self, reason: str = "Manual reset"):
        """Reset privacy budget (use with caution in production)"""
        logger.info(f"Privacy budget reset: {reason}")
        self.consumption_log.append({
            'indicator': 'BUDGET_RESET',
            'epsilon': -self.current_consumption,
            'timestamp': datetime.now(),
            'reason': reason,
            'cumulative': 0
        })
        self.current_consumption = 0.0

class SmallCellSuppression:
    """Implement small-cell suppression for privacy protection"""
    
    def __init__(self, threshold: int = 10):
        self.threshold = threshold
        
    def suppress_counts(self, data: pd.DataFrame, count_column: str, 
                       group_columns: List[str] = None) -> pd.DataFrame:
        """Apply primary suppression to small cells"""
        result = data.copy()
        
        # Apply primary suppression
        small_cells = result[count_column] < self.threshold
        result.loc[small_cells, count_column] = -1  # Use -1 to indicate suppressed values
        result.loc[small_cells, 'suppressed'] = True
        
        if 'suppressed' not in result.columns:
            result['suppressed'] = False
            result.loc[small_cells, 'suppressed'] = True
        
        logger.info(f"Suppressed {small_cells.sum()} small cells (threshold: {self.threshold})")
        return result
    
    def secondary_suppression(self, data: pd.DataFrame, count_column: str,
                            group_columns: List[str]) -> pd.DataFrame:
        """Apply secondary suppression to prevent back-calculation"""
        result = data.copy()
        
        if not group_columns:
            return result
        
        # For each group, check if suppressed cells can be back-calculated
        for group_col in group_columns:
            for group_val in result[group_col].unique():
                group_data = result[result[group_col] == group_val]
                suppressed_count = group_data['suppressed'].sum()
                total_rows = len(group_data)
                
                # If only one cell is suppressed in a small group, suppress another
                if suppressed_count == 1 and total_rows <= 3:
                    # Find the smallest non-suppressed cell to suppress
                    non_suppressed = group_data[~group_data['suppressed']]
                    if len(non_suppressed) > 0:
                        min_idx = non_suppressed[count_column].idxmin()
                        result.loc[min_idx, count_column] = -1
                        result.loc[min_idx, 'suppressed'] = True
                        logger.info(f"Applied secondary suppression in group {group_col}={group_val}")
        
        return result
    
    def apply_suppression(self, data: pd.DataFrame, count_column: str,
                         group_columns: List[str] = None,
                         enable_secondary: bool = True) -> pd.DataFrame:
        """Apply complete suppression strategy"""
        # Primary suppression
        result = self.suppress_counts(data, count_column, group_columns)
        
        # Secondary suppression if enabled
        if enable_secondary and group_columns:
            result = self.secondary_suppression(result, count_column, group_columns)
        
        return result

class DifferentialPrivacy:
    """Implement differential privacy mechanisms"""
    
    def __init__(self, epsilon: float = 1.0):
        self.epsilon = epsilon
        
    def laplace_noise(self, sensitivity: float, size: int = 1) -> Union[float, np.ndarray]:
        """Generate Laplace noise for differential privacy"""
        scale = sensitivity / self.epsilon
        if size == 1:
            return np.random.laplace(0, scale)
        return np.random.laplace(0, scale, size)
    
    def geometric_noise(self, sensitivity: int = 1, size: int = 1) -> Union[int, np.ndarray]:
        """Generate geometric noise for count queries"""
        # Geometric mechanism for discrete counts
        alpha = np.exp(-self.epsilon / sensitivity)
        
        def single_geometric():
            # Sample from geometric distribution
            u = np.random.uniform(0, 1)
            if u == 0:
                u = 1e-10  # Avoid log(0)
            noise = int(np.ceil(np.log(u) / np.log(alpha)))
            # Make noise symmetric
            return noise if np.random.random() < 0.5 else -noise
        
        if size == 1:
            return single_geometric()
        return np.array([single_geometric() for _ in range(size)])
    
    def add_noise_to_counts(self, counts: pd.Series, sensitivity: int = 1) -> pd.Series:
        """Add differential privacy noise to count data"""
        noise = self.geometric_noise(sensitivity, len(counts))
        noisy_counts = counts + noise
        # Ensure non-negative counts
        noisy_counts = np.maximum(noisy_counts, 0)
        return pd.Series(noisy_counts, index=counts.index)
    
    def add_noise_to_rates(self, rates: pd.Series, count_sensitivity: int = 1,
                          denominator_sensitivity: int = 1) -> pd.Series:
        """Add noise to rate calculations while preserving rate bounds"""
        # For rates, we need to add noise to both numerator and denominator
        # This is a simplified approach - in practice, more sophisticated methods exist
        noise = self.laplace_noise(max(count_sensitivity, denominator_sensitivity), len(rates))
        noisy_rates = rates + noise
        # Clip rates to valid range [0, 1]
        noisy_rates = np.clip(noisy_rates, 0, 1)
        return pd.Series(noisy_rates, index=rates.index)

class PrivacyProtectionService:
    """Main service for privacy protection in AHRI dashboard"""
    
    def __init__(self, config: PrivacyConfig = None):
        self.config = config or PrivacyConfig()
        self.budget_tracker = PrivacyBudgetTracker(self.config.max_privacy_budget)
        self.small_cell_suppressor = SmallCellSuppression(self.config.small_cell_threshold)
        self.dp_engine = DifferentialPrivacy(self.config.epsilon_per_indicator)
        
    def protect_health_indicator(self, data: pd.DataFrame, indicator_name: str,
                                count_column: str, area_column: str = 'area_id',
                                time_column: str = 'week') -> Dict:
        """Apply complete privacy protection to a health indicator"""
        
        protected_data = data.copy()
        privacy_applied = []
        
        # Step 1: Small-cell suppression
        protected_data = self.small_cell_suppressor.apply_suppression(
            protected_data, 
            count_column,
            [area_column, time_column],
            self.config.enable_secondary_suppression
        )
        privacy_applied.append("small_cell_suppression")
        
        # Step 2: Differential privacy (if enabled and budget available)
        if self.config.enable_differential_privacy:
            if self.budget_tracker.can_spend(self.config.epsilon_per_indicator):
                # Apply DP noise to non-suppressed values
                non_suppressed = ~protected_data['suppressed']
                if non_suppressed.sum() > 0:
                    original_counts = protected_data.loc[non_suppressed, count_column]
                    noisy_counts = self.dp_engine.add_noise_to_counts(original_counts)
                    protected_data.loc[non_suppressed, count_column] = noisy_counts
                    
                    # Update privacy budget
                    self.budget_tracker.spend_budget(indicator_name, self.config.epsilon_per_indicator)
                    privacy_applied.append("differential_privacy")
                else:
                    logger.warning(f"No non-suppressed data available for DP on {indicator_name}")
            else:
                logger.warning(f"Insufficient privacy budget for DP on {indicator_name}")
        
        # Step 3: Create privacy labels
        protected_data['privacy_label'] = self._create_privacy_labels(protected_data)
        
        return {
            'data': protected_data,
            'privacy_methods': privacy_applied,
            'suppressed_count': protected_data['suppressed'].sum(),
            'total_count': len(protected_data),
            'privacy_budget_used': self.config.epsilon_per_indicator if 'differential_privacy' in privacy_applied else 0,
            'privacy_budget_remaining': self.budget_tracker.remaining_budget()
        }
    
    def _create_privacy_labels(self, data: pd.DataFrame) -> pd.Series:
        """Create privacy labels for display"""
        labels = pd.Series('', index=data.index)
        
        # Label suppressed cells
        suppressed = data['suppressed']
        labels[suppressed] = f'Suppressed (<{self.config.small_cell_threshold})'
        
        # Label DP-protected cells
        if self.config.enable_differential_privacy:
            non_suppressed = ~suppressed
            labels[non_suppressed] = f'DP-protected (ε={self.config.epsilon_per_indicator})'
        
        return labels
    
    def get_privacy_dashboard_data(self) -> Dict:
        """Get data for privacy dashboard/meter"""
        budget_summary = self.budget_tracker.get_consumption_summary()
        
        return {
            'privacy_config': {
                'small_cell_threshold': self.config.small_cell_threshold,
                'differential_privacy_enabled': self.config.enable_differential_privacy,
                'epsilon_per_indicator': self.config.epsilon_per_indicator,
                'max_privacy_budget': self.config.max_privacy_budget
            },
            'budget_status': budget_summary,
            'last_updated': datetime.now().isoformat()
        }

# Utility functions for dashboard integration

def format_privacy_label(value: Union[int, float], privacy_label: str, 
                        is_suppressed: bool = False) -> str:
    """Format values with privacy labels for display"""
    if is_suppressed:
        return f"<{privacy_label.split('(')[1]}"  # Extract threshold from label
    else:
        return f"{value} ({privacy_label})"

def create_privacy_badge(privacy_methods: List[str], epsilon_used: float = None) -> str:
    """Create privacy protection badge for UI"""
    badges = []
    
    if 'small_cell_suppression' in privacy_methods:
        badges.append("🔒 Small-cell protected")
    
    if 'differential_privacy' in privacy_methods and epsilon_used:
        badges.append(f"🎲 DP (ε={epsilon_used:.1f})")
    
    return " | ".join(badges) if badges else "No privacy protection"

def validate_privacy_compliance(data: pd.DataFrame, min_threshold: int = 10) -> Dict:
    """Validate that data meets privacy compliance requirements"""
    issues = []
    
    # Check for small cells that should be suppressed
    if 'suppressed' in data.columns:
        unsuppressed_small = data[(data.get('count', 0) < min_threshold) & (~data['suppressed'])]
        if len(unsuppressed_small) > 0:
            issues.append(f"Found {len(unsuppressed_small)} unsuppressed small cells")
    
    # Check for negative values (which indicate suppression)
    numeric_cols = data.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        if (data[col] < 0).any():
            negative_count = (data[col] < 0).sum()
            issues.append(f"Column {col} has {negative_count} negative values (suppressed data)")
    
    return {
        'compliant': len(issues) == 0,
        'issues': issues,
        'total_rows': len(data),
        'suppressed_rows': data.get('suppressed', pd.Series(False, index=data.index)).sum()
    }