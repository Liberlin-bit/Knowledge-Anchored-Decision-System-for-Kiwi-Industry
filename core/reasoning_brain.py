import os
import json
import numpy as np
import pandas as pd
import yaml
from pathlib import Path
from datetime import datetime


class BayesianReasoningEngine:
    """
    Bayesian Network-based causal inference engine for KADS-Kiwi.
    Computes credit scores based on expert knowledge and satellite evidence.
    """

    def __init__(self, config_path: str = "config/expert_rules.yaml"):
        self.config_path = config_path
        self.config = self._load_config()
        self.results_dir = Path("data/results")
        self.results_dir.mkdir(parents=True, exist_ok=True)

    def _load_config(self):
        if Path(self.config_path).exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return {}

    def _calculate_trust_probability(self, fertilizer: str, 
                                      satellite_trend: float) -> dict:
        fertilizer = fertilizer.strip()
        
        trust_rules = {
            ('Organic', 'increase'): {'high': 0.95, 'medium': 0.04, 'low': 0.01},
            ('Organic', 'decrease'): {'high': 0.15, 'medium': 0.35, 'low': 0.50},
            ('Green', 'increase'): {'high': 0.80, 'medium': 0.15, 'low': 0.05},
            ('Green', 'decrease'): {'high': 0.20, 'medium': 0.40, 'low': 0.40},
            ('Chemical', 'increase'): {'high': 0.50, 'medium': 0.30, 'low': 0.20},
            ('Chemical', 'decrease'): {'high': 0.30, 'medium': 0.35, 'low': 0.35},
        }
        
        trend_direction = 'increase' if satellite_trend > 0 else 'decrease'
        
        if (fertilizer, trend_direction) in trust_rules:
            probs = trust_rules[(fertilizer, trend_direction)]
        else:
            probs = {'high': 0.5, 'medium': 0.3, 'low': 0.2}
        
        return probs

    def _calculate_credit_score(self, trust_probs: dict, 
                              gov_order: int, equipment: str,
                              area_size: float) -> dict:
        base_trust = (trust_probs.get('high', 0.5) * 1.0 + 
                    trust_probs.get('medium', 0.3) * 0.6 +
                    trust_probs.get('low', 0.2) * 0.2)
        
        score = base_trust
        
        if gov_order == 1:
            order_boost = self.config.get('gov_order_rules', {}).get('has_order', {}).get(
                'default_credit_boost', 0.2)
            score += order_boost
        
        if equipment == 'Advanced':
            score += 0.10
        elif equipment == 'Intermediate':
            score += 0.05
        
        if area_size > 100:
            score += 0.05
        elif area_size < 20:
            score -= 0.05
        
        score = max(0.0, min(1.0, score))
        
        thresholds = self.config.get('credit_thresholds', {})
        if score >= thresholds.get('A', {}).get('min_score', 0.85):
            label = 'A'
            color = thresholds.get('A', {}).get('color', 'green')
        elif score >= thresholds.get('B', {}).get('min_score', 0.6):
            label = 'B'
            color = thresholds.get('B', {}).get('color', 'blue')
        else:
            label = 'C'
            color = thresholds.get('C', {}).get('color', 'red')
        
        return {
            'score': round(score, 3),
            'label': label,
            'color': color,
            'reasoning': self._generate_reasoning(trust_probs, gov_order, equipment, score)
        }

    def _generate_reasoning(self, trust_probs: dict, gov_order: int, 
                       equipment: str, score: float) -> list:
        reasons = []
        
        if trust_probs.get('high', 0) > 0.7:
            reasons.append("卫星指标与申报管理方式高度吻合")
        elif trust_probs.get('low', 0) > 0.4:
            reasons.append("卫星实测值与申报不符，存在虚假申报风险")
        
        if gov_order == 1:
            reasons.append("有政府/龙头企业订单，稳定性高")
        
        if equipment == 'Advanced':
            reasons.append("规模化经营，设备先进")
        
        if score < 0.6:
            reasons.append("建议下调授信额度")
        
        return reasons

    def process_farmer(self, farmer_data: dict, satellite_trend: float) -> dict:
        fertilizer = farmer_data.get('Fertilizer', 'Chemical')
        gov_order = farmer_data.get('Gov_Order', 0)
        equipment = farmer_data.get('Equipment', 'Basic')
        area_size = farmer_data.get('Area_Size', 10)
        
        trust_probs = self._calculate_trust_probability(fertilizer, satellite_trend)
        
        credit_result = self._calculate_credit_score(
            trust_probs, gov_order, equipment, area_size
        )
        
        return {
            'farm_id': farmer_data.get('Farm_ID', 'UNKNOWN'),
            'inputs': {
                'fertilizer': fertilizer,
                'equipment': equipment,
                'area_size': area_size,
                'gov_order': gov_order,
                'satellite_trend': satellite_trend
            },
            'trust': trust_probs,
            'credit_score': credit_result['score'],
            'credit_label': credit_result['label'],
            'color': credit_result['color'],
            'reasoning': credit_result['reasoning'],
            'timestamp': datetime.now().isoformat()
        }

    def batch_process(self, farmer_df: pd.DataFrame, 
                   satellite_trend_dict: dict) -> pd.DataFrame:
        results = []
        
        for _, farmer in farmer_df.iterrows():
            farm_id = farmer['Farm_ID']
            trend = satellite_trend_dict.get(farm_id, 0.0)
            
            farmer_data = farmer.to_dict()
            result = self.process_farmer(farmer_data, trend)
            results.append(result)
        
        return pd.DataFrame(results)

    def run_interactive(self):
        print("\n" + "="*60)
        print("KADS-Kiwi 贝叶斯推理引擎 - 交互模式")
        print("="*60)
        
        farmer_data = {}
        farmer_data['Farm_ID'] = input("农户ID: ").strip() or "FARM_001"
        farmer_data['Area_Size'] = float(input("种植面积(亩): ") or 50)
        farmer_data['Variety'] = input("品种(Red/Green/Yellow): ").strip() or "Green"
        farmer_data['Fertilizer'] = input("肥料(Chemical/Green/Organic): ").strip() or "Chemical"
        farmer_data['Equipment'] = input("设备(Basic/Intermediate/Advanced): ").strip() or "Basic"
        farmer_data['Gov_Order'] = int(input("政府订单(0/1): ") or 0)
        
        trend_input = input("卫星NDVI趋势(正数=增长,负数=下降): ").strip()
        satellite_trend = float(trend_input) if trend_input else 0.0
        
        result = self.process_farmer(farmer_data, satellite_trend)
        
        print("\n" + "-"*60)
        print("推理结果:")
        print("-"*60)
        print(f"农户ID: {result['farm_id']}")
        print(f"信用评分: {result['credit_score']:.3f} ({result['credit_label']}级)")
        print(f"\n推理过程:")
        for reason in result['reasoning']:
            print(f"  - {reason}")
        
        print("-"*60)
        
        return result


if __name__ == "__main__":
    engine = BayesianReasoningEngine()
    engine.run_interactive()