import os
import json
import glob
import numpy as np
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
import yaml
from pathlib import Path


class LandsatHandler:
    SCALE_FACTOR = 0.0000275
    OFFSET = -0.2
    PCF = 1.08

    QA_CLOUD_BITS = {
        'dilated_cloud': 1,
        'cloud': 3,
        'cloud_shadow': 4
    }

    def __init__(self, data_root: str = "data/raw_satellite"):
        self.data_root = data_root
        self.config = self._load_config()
        self.cache_dir = Path("sensors")
        self.cache_dir.mkdir(exist_ok=True)

    def _load_config(self):
        config_path = Path("config/expert_rules.yaml")
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return {}

    def _identify_landsat_sensor(self, folder_path: str) -> str:
        files = os.listdir(folder_path)
        for f in files:
            if f.startswith('LC09'):
                return 'LC09'
            elif f.startswith('LC08'):
                return 'LC08'
        return 'Unknown'

    def _find_band_files(self, folder_path: str, band: str):
        pattern = os.path.join(folder_path, f"*_SR_{band}.TIF")
        matches = glob.glob(pattern)
        if matches:
            return matches[0]
        return None

    def _find_qa_pixel(self, folder_path: str):
        pattern = os.path.join(folder_path, f"*_QA_PIXEL.TIF")
        matches = glob.glob(pattern)
        if matches:
            return matches[0]
        return None

    def _apply_scaling(self, dn_array: np.ndarray) -> np.ndarray:
        return (dn_array * self.SCALE_FACTOR) + self.OFFSET

    def _get_clear_mask(self, qa_pixel_array: np.ndarray) -> np.ndarray:
        mask = np.zeros_like(qa_pixel_array, dtype=bool)
        for bit_name, bit_pos in self.QA_CLOUD_BITS.items():
            bit_mask = (qa_pixel_array & (1 << bit_pos)) != 0
            mask = mask | bit_mask
        return ~mask

    def extract_point_ndvi(self, folder_path: str, lat: float, lon: float, 
                         buffer_size: int = 1) -> dict:
        sensor = self._identify_landsat_sensor(folder_path)
        b4_path = self._find_band_files(folder_path, 'B4')
        b5_path = self._find_band_files(folder_path, 'B5')
        qa_path = self._find_qa_pixel(folder_path)

        if not all([b4_path, b5_path, qa_path]):
            return {
                'status': 'error',
                'message': 'Missing required band files',
                'ndvi': None
            }

        with rasterio.open(b4_path) as b4, \
             rasterio.open(b5_path) as b5, \
             rasterio.open(qa_path) as qa:
            # 使用正确的坐标转换: 先把 WGS84 转换到影像的 CRS
            from rasterio.warp import transform
            dst_crs = b4.crs
            x_coords, y_coords = transform('EPSG:4326', str(dst_crs), [lon], [lat])
            x, y = x_coords[0], y_coords[0]
            
            # 检查坐标是否在影像范围内
            bounds = b4.bounds
            if not (bounds.left <= x <= bounds.right and bounds.bottom <= y <= bounds.top):
                return {
                    'status': 'out_of_bounds',
                    'message': 'Coordinates outside image coverage',
                    'ndvi': None
                }
            
            py, px = b4.index(x, y)

            buffer_h = buffer_size
            buffer_w = buffer_size
            h, w = b4.shape
            py_start = max(0, py - buffer_h)
            py_end = min(h, py + buffer_h + 1)
            px_start = max(0, px - buffer_w)
            px_end = min(w, px + buffer_w + 1)

            b4_data = b4.read(1)[py_start:py_end, px_start:px_end]
            b5_data = b5.read(1)[py_start:py_end, px_start:px_end]
            qa_data = qa.read(1)[py_start:py_end, px_start:px_end]

            b4_reflectance = self._apply_scaling(b4_data.astype(np.float32))
            b5_reflectance = self._apply_scaling(b5_data.astype(np.float32))

            clear_mask = self._get_clear_mask(qa_data)
            valid_count = np.sum(clear_mask)
            total_count = clear_mask.size

            if valid_count == 0:
                return {
                    'status': 'cloudy',
                    'message': 'All pixels cloud-contaminated',
                    'ndvi': None,
                    'valid_ratio': 0.0
                }

            valid_b4 = b4_reflectance[clear_mask]
            valid_b5 = b5_reflectance[clear_mask]

            mean_b4 = np.mean(valid_b4)
            mean_b5 = np.mean(valid_b5)

            denominator = mean_b5 + mean_b4
            if denominator == 0:
                return {
                    'status': 'error',
                    'message': 'Division by zero in NDVI',
                    'ndvi': None
                }

            ndvi = (mean_b5 - mean_b4) / denominator

            return {
                'status': 'success',
                'sensor': sensor,
                'lat': lat,
                'lon': lon,
                'b4_reflectance': float(mean_b4),
                'b5_reflectance': float(mean_b5),
                'ndvi_raw': float(ndvi),
                'valid_pixels': int(valid_count),
                'total_pixels': int(total_count),
                'valid_ratio': float(valid_count / total_count)
            }

    def compute_trend(self, folder_2023: str, folder_2024: str, 
                    lat: float, lon: float) -> dict:
        result_23 = self.extract_point_ndvi(folder_2023, lat, lon)
        result_24 = self.extract_point_ndvi(folder_2024, lat, lon)

        if result_23['status'] != 'success' or result_24['status'] != 'success':
            return {
                'status': 'error',
                'message': f"Extraction failed: 23={result_23['status']}, 24={result_24['status']}",
                'ndvi_trend': None
            }

        ndvi_23 = result_23['ndvi_raw'] * self.PCF
        ndvi_24 = result_24['ndvi_raw']
        trend = ndvi_24 - ndvi_23

        return {
            'status': 'success',
            'ndvi_2023_aug': float(result_23['ndvi_raw']),
            'ndvi_2023_aug_adjusted': float(ndvi_23),
            'ndvi_2024_july': float(ndvi_24),
            'ndvi_trend': float(trend),
            'trend_direction': 'increase' if trend > 0 else 'decrease',
            '2023': result_23,
            '2024': result_24
        }


def extract_all_parcels(cache_file: str = "sensors/satellite_index.json"):
    from datetime import datetime
    import json

    data_root = Path("data/raw_satellite")
    folder_23 = data_root / "23_08"
    folder_24 = data_root / "24_07"

    handler = LandsatHandler(str(data_root))

    demo_parcels = [
        {"id": "PARCEL_001", "lat": 34.6, "lon": 108.9},
        {"id": "PARCEL_002", "lat": 34.2, "lon": 109.5},
    ]

    results = []
    for parcel in demo_parcels:
        trend = handler.compute_trend(
            str(folder_23), 
            str(folder_24),
            parcel['lat'], 
            parcel['lon']
        )
        trend['parcel_id'] = parcel['id']
        trend['timestamp'] = datetime.now().isoformat()
        results.append(trend)

    with open(cache_file, 'w', encoding='utf-8') as f:
        json.dump({
            'extracted_at': datetime.now().isoformat(),
            'parcels': results
        }, f, indent=2, ensure_ascii=False)

    return results


if __name__ == "__main__":
    handler = LandsatHandler()
    folder_23 = "data/raw_satellite/23_08"
    folder_24 = "data/raw_satellite/24_07"
    
    demo_lat, demo_lon = 30.5, 114.3
    result = handler.compute_trend(folder_23, folder_24, demo_lat, demo_lon)
    print(json.dumps(result, indent=2, ensure_ascii=False))