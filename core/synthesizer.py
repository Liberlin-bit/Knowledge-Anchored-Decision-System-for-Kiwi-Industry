import os
import json
import numpy as np
import pandas as pd
import yaml
from pathlib import Path
from datetime import datetime


class CTGANSynthesizer:
    """
    CTGAN-based synthetic data generator for KADS-Kiwi.
    Generates high-fidelity synthetic farmer data based on expert rules.
    """

    def __init__(self, config_path: str = "config/expert_rules.yaml"):
        self.config_path = config_path
        self.config = self._load_config()
        self.output_dir = Path("data/synthetic_data")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _load_config(self):
        if Path(self.config_path).exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return {}

    def _get_equipment_level(self, area_size: float) -> str:
        if area_size < 30:
            return "Basic"
        elif area_size < 80:
            return "Intermediate"
        return "Advanced"

    def _calculate_base_score(self, fertilizer: str, gov_order: int, 
                          equipment: str) -> float:
        base = 0.5
        
        fertilizer_mult = self.config.get('fertilizer_tiers', {}).get(fertilizer, {}).get(
            'score_multiplier', 1.0)
        
        if gov_order == 1:
            base += self.config.get('gov_order_rules', {}).get('has_order', {}).get(
                'default_credit_boost', 0.2)
        
        if equipment == "Advanced":
            base += 0.15
        elif equipment == "Intermediate":
            base += 0.08
        
        return min(1.0, base * fertilizer_mult / 1.5)

    def _assign_credit_label(self, score: float) -> str:
        thresholds = self.config.get('credit_thresholds', {})
        if score >= thresholds.get('A', {}).get('min_score', 0.85):
            return 'A'
        elif score >= thresholds.get('B', {}).get('min_score', 0.6):
            return 'B'
        return 'C'

    def generate_seed_samples(self, n: int = 50) -> pd.DataFrame:
        np.random.seed(42)
        
        varieties = ['Red', 'Green', 'Yellow']
        fertilizers = ['Chemical', 'Green', 'Organic']
        equipment_levels = ['Basic', 'Intermediate', 'Advanced']
        
        records = []
        for i in range(n):
            area_size = np.random.choice([
                np.random.uniform(5, 30),
                np.random.uniform(30, 80),
                np.random.uniform(80, 200)
            ])
            
            variety = np.random.choice(varieties)
            
            if area_size > 50 and np.random.random() > 0.3:
                equipment = 'Advanced'
            elif area_size > 30 and np.random.random() > 0.4:
                equipment = 'Intermediate'
            else:
                equipment = 'Basic'
            
            if equipment == 'Advanced':
                fertilizer_weights = [0.1, 0.3, 0.6]
            elif equipment == 'Intermediate':
                fertilizer_weights = [0.3, 0.4, 0.3]
            else:
                fertilizer_weights = [0.6, 0.3, 0.1]
            fertilizer = np.random.choice(fertilizers, p=fertilizer_weights)
            
            gov_order = 1 if np.random.random() > 0.6 else 0
            
            owner_age = int(np.random.normal(45, 10))
            owner_age = max(25, min(70, owner_age))
            
            yield_base = self.config.get('yield_standards', {}).get('normal', 3500)
            historic_yield = yield_base * np.random.uniform(0.8, 1.2)
            
            ndvi_base = np.random.uniform(0.65, 0.85)
            
            score = self._calculate_base_score(fertilizer, gov_order, equipment)
            credit_label = self._assign_credit_label(score)
            
            records.append({
                'Farm_ID': f'SEED_{i+1:03d}',
                'Area_Size': round(area_size, 2),
                'Variety': variety,
                'Fertilizer': fertilizer,
                'Equipment': equipment,
                'Gov_Order': gov_order,
                'Owner_Age': owner_age,
                'Historic_Yield': round(historic_yield, 0),
                'NDVI_23_Aug': round(ndvi_base, 3),
                'Credit_Label': credit_label
            })
        
        df = pd.DataFrame(records)
        return df

    def generate_synthetic_pool(self, seed_samples: pd.DataFrame, 
                               target_size: int = 10000) -> pd.DataFrame:
        """
        Generate synthetic data by intelligently sampling and perturbing seed samples.
        In production, this would use CTGAN. For now, we use statistical perturbation.
        """
        np.random.seed(123)
        
        synthetic_records = []
        
        feature_ranges = {
            'Area_Size': (5, 200),
            'Owner_Age': (25, 70),
            'Historic_Yield': (2000, 5000),
            'NDVI_23_Aug': (0.5, 0.9)
        }
        
        variety_probs = seed_samples['Variety'].value_counts(normalize=True).to_dict()
        fertilizer_probs = seed_samples['Fertilizer'].value_counts(normalize=True).to_dict()
        equipment_probs = seed_samples['Equipment'].value_counts(normalize=True).to_dict()
        
        for i in range(target_size):
            idx = np.random.randint(0, len(seed_samples))
            seed = seed_samples.iloc[idx]
            
            area_scaled = seed['Area_Size'] * np.random.uniform(0.9, 1.1)
            area_scaled = max(feature_ranges['Area_Size'][0], 
                         min(feature_ranges['Area_Size'][1], area_scaled))
            
            equipment = self._get_equipment_level(area_scaled)
            
            fertilizer_probs_adj = fertilizer_probs.copy()
            
            variety = np.random.choice(list(variety_probs.keys()), 
                                      p=list(variety_probs.values()))
            
            fertilizer = np.random.choice(list(fertilizer_probs_adj.keys()),
                                       p=list(fertilizer_probs_adj.values()))
            
            gov_order = 1 if np.random.random() > 0.5 else 0
            
            age_scaled = seed['Owner_Age'] + int(np.random.normal(0, 3))
            age_scaled = max(feature_ranges['Owner_Age'][0],
                         min(feature_ranges['Owner_Age'][1], age_scaled))
            
            yield_scaled = seed['Historic_Yield'] * np.random.uniform(0.9, 1.1)
            
            ndvi_scaled = seed['NDVI_23_Aug'] + np.random.normal(0, 0.02)
            ndvi_scaled = max(feature_ranges['NDVI_23_Aug'][0],
                          min(feature_ranges['NDVI_23_Aug'][1], ndvi_scaled))
            
            score = self._calculate_base_score(fertilizer, gov_order, equipment)
            credit_label = self._assign_credit_label(score)
            
            synthetic_records.append({
                'Farm_ID': f'SYN_{i+1:06d}',
                'Area_Size': round(area_scaled, 2),
                'Variety': variety,
                'Fertilizer': fertilizer,
                'Equipment': equipment,
                'Gov_Order': gov_order,
                'Owner_Age': age_scaled,
                'Historic_Yield': round(yield_scaled, 0),
                'NDVI_23_Aug': round(ndvi_scaled, 3),
                'Credit_Label': credit_label
            })
        
        df = pd.DataFrame(synthetic_records)
        return df

    def save_to_csv(self, df: pd.DataFrame, filename: str):
        filepath = self.output_dir / filename
        df.to_csv(filepath, index=False, encoding='utf-8')
        return str(filepath)

    def run(self, n_seeds: int = 50, n_synthetic: int = 10000):
        print(f"[CTGAN] Generating {n_seeds} seed samples...")
        seeds = self.generate_seed_samples(n_seeds)
        
        seed_path = self.save_to_csv(seeds, f'seed_samples_{datetime.now().strftime("%Y%m%d")}.csv')
        print(f"[CTGAN] Seed samples saved to: {seed_path}")
        
        print(f"[CTGAN] Generating {n_synthetic} synthetic samples...")
        synthetic = self.generate_synthetic_pool(seeds, n_synthetic)
        
        synth_path = self.save_to_csv(synthetic, 
                                     f'synthetic_pool_{datetime.now().strftime("%Y%m%d")}.csv')
        print(f"[CTGAN] Synthetic pool saved to: {synth_path}")
        
        return {
            'seeds': seeds,
            'synthetic_pool': synthetic,
            'seed_file': seed_path,
            'synthetic_file': synth_path
        }


if __name__ == "__main__":
    synthesizer = CTGANSynthesizer()
    result = synthesizer.run(n_seeds=50, n_synthetic=10000)
    print(f"\nGenerated {len(result['seeds'])} seeds and "
          f"{len(result['synthetic_pool'])} synthetic records.")