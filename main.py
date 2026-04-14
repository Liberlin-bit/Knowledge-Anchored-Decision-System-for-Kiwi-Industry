#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
KADS-Kiwi 主程序入口
Knowledge-Anchored Decision System for Kiwi Industry

Usage:
    python main.py              # 运行全流程
    python main.py --step extract   # 仅提取卫星数据
    python main.py --step synthesize # 仅生成合成数据
    python main.py --step reason   # 仅运行推理
    python main.py --ui         # 启动Streamlit界面
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime


def step_synthesize():
    """Step 2: 生成合成数据"""
    print("\n" + "="*60)
    print("Step 2: 数据合成 - CTGAN引擎")
    print("="*60)
    
    from core.synthesizer import CTGANSynthesizer
    
    synthesizer = CTGANSynthesizer("config/expert_rules.yaml")
    result = synthesizer.run(n_seeds=50, n_synthetic=10000)
    
    print("\n[完成] 合成数据生成完毕")
    print(f"  - 种子样本: {len(result['seeds'])} 条")
    print(f"  - 合成样本: {len(result['synthetic_pool'])} 条")
    
    return result


def step_extract():
    """Step 1: 提取卫星数据"""
    print("\n" + "="*60)
    print("Step 1: 卫星数据提取 - 遥感引擎")
    print("="*60)
    
    try:
        from core.gis_processor import extract_all_parcels
        
        results = extract_all_parcels("sensors/satellite_index.json")
        
        print(f"\n[完成] 卫星数据提取完毕")
        for parcel in results:
            trend = parcel.get('ndvi_trend', 0) or 0
            print(f"  - {parcel.get('parcel_id')}: NDVI趋势={trend:+.3f}")
        
        return results
    
    except ImportError as e:
        print(f"[错误] 缺少依赖库: {e}")
        print("请运行: pip install rasterio numpy pyyaml")
        return None


def step_reason():
    """Step 3: 贝叶斯推理"""
    print("\n" + "="*60)
    print("Step 3: 贝叶斯推理 - 因果大脑")
    print("="*60)
    
    import pandas as pd
    import json
    from core.reasoning_brain import BayesianReasoningEngine
    
    farmer_df = None
    data_dir = Path("data/synthetic_data")
    csv_files = list(data_dir.glob("synthetic_pool_*.csv"))
    if csv_files:
        latest = sorted(csv_files)[-1]
        farmer_df = pd.read_csv(latest)
        print(f"已加载合成数据: {len(farmer_df)} 条")
    
    sat_data = None
    sat_file = Path("sensors/satellite_index.json")
    if sat_file.exists():
        with open(sat_file, 'r', encoding='utf-8') as f:
            sat_data = json.load(f)
    
    if farmer_df is None:
        print("[错误] 请先运行合成数据生成")
        return None
    
    engine = BayesianReasoningEngine()
    
    trends = {}
    if sat_data:
        for parcel in sat_data.get('parcels', []):
            trends[parcel.get('parcel_id')] = parcel.get('ndvi_trend', 0)
    
    results = engine.batch_process(farmer_df.head(10), trends)
    
    output_path = Path("data/results/credit_scores.csv")
    output_path.parent.mkdir(exist_ok=True)
    results.to_csv(output_path, index=False)
    
    print(f"\n[完成] 推理完成，结果已保存至: {output_path}")
    print("\n前5条结果预览:")
    print(results[['farm_id', 'credit_score', 'credit_label']].head())
    
    return results


def run_full_pipeline():
    """运行全流程"""
    print("\n" + "#"*60)
    print("# KADS-Kiwi 全流程演示")
    print("#"*60)
    print(f"# 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("#"*60)
    
    step_extract()
    step_synthesize()
    step_reason()
    
    print("\n" + "#"*60)
    print("# 全流程完成!")
    print("# 运行 'python main.py --ui' 启动可视化界面")
    print("#"*60)


def launch_ui():
    """启动Streamlit界面"""
    import subprocess
    print("\n启动Streamlit可视化界面...")
    print("请在浏览器中打开显示的URL")
    subprocess.run(["streamlit", "run", "ui/app.py"])


def main():
    parser = argparse.ArgumentParser(
        description="KADS-Kiwi 主程序"
    )
    parser.add_argument('--step', choices=['extract', 'synthesize', 'reason'],
                      help='仅运行指定步骤')
    parser.add_argument('--ui', action='store_true',
                      help='启动Streamlit界面')
    parser.add_argument('--all', action='store_true',
                      help='运行全流程')
    
    args = parser.parse_args()
    
    if args.ui:
        launch_ui()
    elif args.step == 'extract':
        step_extract()
    elif args.step == 'synthesize':
        step_synthesize()
    elif args.step == 'reason':
        step_reason()
    else:
        run_full_pipeline()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())