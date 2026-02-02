"""
セルフテストスクリプト: LoadImageWithHashAndTimestamp
"""

import sys
import os
from pathlib import Path

# テスト用の画像を作成
from PIL import Image
import numpy as np

def create_test_image(filepath, size=(256, 256), has_alpha=False):
    """テスト用の画像を作成"""
    if has_alpha:
        # RGBAモード（アルファチャンネル付き）
        arr = np.random.randint(0, 255, (size[1], size[0], 4), dtype=np.uint8)
        img = Image.fromarray(arr, 'RGBA')
    else:
        # RGBモード
        arr = np.random.randint(0, 255, (size[1], size[0], 3), dtype=np.uint8)
        img = Image.fromarray(arr, 'RGB')
    
    img.save(filepath)
    print(f"✓ テスト画像を作成: {filepath}")
    return filepath


def test_imports():
    """必要なモジュールのインポートテスト"""
    print("\n=== インポートテスト ===")
    
    try:
        import torch
        print(f"✓ torch: {torch.__version__}")
    except ImportError as e:
        print(f"✗ torch import failed: {e}")
        return False
    
    try:
        import numpy as np
        print(f"✓ numpy: {np.__version__}")
    except ImportError as e:
        print(f"✗ numpy import failed: {e}")
        return False
    
    try:
        from PIL import Image
        print(f"✓ PIL: {Image.__version__}")
    except ImportError as e:
        print(f"✗ PIL import failed: {e}")
        return False
    
    try:
        import ntplib
        print(f"✓ ntplib: available")
    except ImportError:
        print(f"⚠ ntplib: not available (optional)")
    
    try:
        import requests
        print(f"✓ requests: {requests.__version__}")
    except ImportError:
        print(f"⚠ requests: not available (optional)")
    
    return True


def test_time_functions():
    """時刻取得機能のテスト"""
    print("\n=== 時刻取得機能テスト ===")
    
    from datetime import datetime, timezone
    
    # ローカル時刻テスト
    local_time = datetime.now(timezone.utc).isoformat()
    print(f"✓ ローカル時刻: {local_time}")
    
    # NTP時刻テスト
    try:
        import ntplib
        client = ntplib.NTPClient()
        response = client.request('pool.ntp.org', timeout=5)
        ntp_time = datetime.fromtimestamp(response.tx_time, timezone.utc).isoformat()
        print(f"✓ NTP時刻: {ntp_time}")
    except Exception as e:
        print(f"⚠ NTP取得失敗: {str(e)[:50]}")
    
    # HTTPS時刻テスト
    try:
        import requests
        response = requests.get('https://worldtimeapi.org/api/ip', timeout=5)
        if response.status_code == 200:
            data = response.json()
            https_time = data.get('datetime', 'N/A')
            print(f"✓ HTTPS時刻: {https_time}")
    except Exception as e:
        print(f"⚠ HTTPS取得失敗: {str(e)[:50]}")
    
    return True


def test_hash_calculation():
    """ハッシュ計算のテスト"""
    print("\n=== SHA256ハッシュ計算テスト ===")
    
    import hashlib
    
    # テスト用一時ファイル作成
    test_dir = Path(__file__).parent / "test_data"
    test_dir.mkdir(exist_ok=True)
    
    test_file = test_dir / "test_hash.txt"
    test_content = b"Hello, ComfyUI!"
    test_file.write_bytes(test_content)
    
    # ハッシュ計算
    m = hashlib.sha256()
    m.update(test_content)
    expected_hash = m.digest().hex()
    
    # ファイルから読み込んでハッシュ計算
    m2 = hashlib.sha256()
    with open(test_file, 'rb') as f:
        m2.update(f.read())
    calculated_hash = m2.digest().hex()
    
    if expected_hash == calculated_hash:
        print(f"✓ ハッシュ計算成功: {calculated_hash}")
        return True
    else:
        print(f"✗ ハッシュ不一致")
        return False


def test_image_processing():
    """画像処理のテスト"""
    print("\n=== 画像処理テスト ===")
    
    import torch
    from PIL import Image, ImageOps, ImageSequence
    
    test_dir = Path(__file__).parent / "test_data"
    test_dir.mkdir(exist_ok=True)
    
    # RGB画像テスト
    rgb_path = test_dir / "test_rgb.png"
    create_test_image(rgb_path, size=(128, 128), has_alpha=False)
    
    img = Image.open(rgb_path)
    img_array = np.array(img.convert("RGB")).astype(np.float32) / 255.0
    img_tensor = torch.from_numpy(img_array)[None,]
    
    if img_tensor.shape == (1, 128, 128, 3):
        print(f"✓ RGB画像処理成功: shape={img_tensor.shape}")
    else:
        print(f"✗ RGB画像処理失敗: shape={img_tensor.shape}")
        return False
    
    # RGBA画像テスト
    rgba_path = test_dir / "test_rgba.png"
    create_test_image(rgba_path, size=(128, 128), has_alpha=True)
    
    img = Image.open(rgba_path)
    if 'A' in img.getbands():
        mask = np.array(img.getchannel('A')).astype(np.float32) / 255.0
        mask_tensor = 1. - torch.from_numpy(mask)
        print(f"✓ アルファマスク抽出成功: shape={mask_tensor.shape}")
    else:
        print(f"✗ アルファマスク抽出失敗")
        return False
    
    return True


def test_node_structure():
    """ノード構造のテスト"""
    print("\n=== ノード構造テスト ===")
    
    # ノードのインポート（ComfyUIモジュールがない環境での簡易テスト）
    try:
        # nodes.pyから直接クラスを読み込む
        import importlib.util
        spec = importlib.util.spec_from_file_location("nodes", Path(__file__).parent / "nodes.py")
        
        if spec and spec.loader:
            # ComfyUIモジュールのモック
            import sys
            
            # folder_pathsモック
            class MockFolderPaths:
                @staticmethod
                def get_input_directory():
                    return str(Path(__file__).parent / "test_data")
                
                @staticmethod
                def filter_files_content_types(files, types):
                    image_exts = ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp']
                    return [f for f in files if any(f.lower().endswith(ext) for ext in image_exts)]
                
                @staticmethod
                def get_annotated_filepath(filepath):
                    return str(Path(__file__).parent / "test_data" / filepath)
                
                @staticmethod
                def exists_annotated_filepath(filepath):
                    return Path(MockFolderPaths.get_annotated_filepath(filepath)).exists()
            
            # node_helpersモック
            class MockNodeHelpers:
                @staticmethod
                def pillow(func, *args, **kwargs):
                    return func(*args, **kwargs)
            
            sys.modules['folder_paths'] = MockFolderPaths
            sys.modules['node_helpers'] = MockNodeHelpers
            
            # ノードモジュールをインポート
            nodes_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(nodes_module)
            
            # クラスの存在確認
            if hasattr(nodes_module, 'LoadImageWithHashAndTimestamp'):
                print("✓ LoadImageWithHashAndTimestampクラスが存在")
                
                node_class = nodes_module.LoadImageWithHashAndTimestamp
                
                # 必須メソッドの確認
                required_methods = ['INPUT_TYPES', 'load_image', 'IS_CHANGED', 'VALIDATE_INPUTS']
                for method in required_methods:
                    if hasattr(node_class, method):
                        print(f"  ✓ {method}メソッドが存在")
                    else:
                        print(f"  ✗ {method}メソッドが存在しない")
                        return False
                
                # 必須属性の確認
                required_attrs = ['CATEGORY', 'RETURN_TYPES', 'RETURN_NAMES', 'FUNCTION']
                for attr in required_attrs:
                    if hasattr(node_class, attr):
                        print(f"  ✓ {attr}属性が存在: {getattr(node_class, attr)}")
                    else:
                        print(f"  ✗ {attr}属性が存在しない")
                        return False
                
                return True
            else:
                print("✗ LoadImageWithHashAndTimestampクラスが見つかりません")
                return False
        
    except Exception as e:
        print(f"✗ ノード構造テスト失敗: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """メインテスト実行"""
    print("=" * 60)
    print("LoadImageWithHashAndTimestamp セルフテスト")
    print("=" * 60)
    
    results = []
    
    # 各テストを実行
    results.append(("インポートテスト", test_imports()))
    results.append(("時刻取得テスト", test_time_functions()))
    results.append(("ハッシュ計算テスト", test_hash_calculation()))
    results.append(("画像処理テスト", test_image_processing()))
    results.append(("ノード構造テスト", test_node_structure()))
    
    # 結果サマリー
    print("\n" + "=" * 60)
    print("テスト結果サマリー")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status} - {name}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\n合計: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("\n🎉 全てのテストに成功しました！")
        return 0
    else:
        print(f"\n⚠ {failed}個のテストが失敗しました")
        return 1


if __name__ == "__main__":
    sys.exit(main())
