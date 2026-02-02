# TJ_ComfyUI_HashRecorder

ComfyUI用カスタムノード：画像読み込み時にSHA256ハッシュとタイムスタンプを記録

## 概要

ComfyUI純正の「Load Image」ノードの完全互換ノードに、以下の機能を追加したカスタムノードです：

- **SHA256ハッシュ値**: 読み込んだ画像ファイルのハッシュ値を出力
- **タイムスタンプ**: 正確な実行時刻を記録（NTP/HTTPS経由）
- **実行ログ**: 詳細な実行情報を記録

## 機能

### 📸 画像読み込み（純正LoadImageと互換）
- ComfyUIの標準入力ディレクトリから画像を読み込み
- マルチフレーム対応（GIF、アニメーション）
- EXIF回転情報の自動適用
- アルファチャンネル（透過情報）の自動抽出

### 🔐 SHA256ハッシュ値出力
- 読み込んだ画像ファイルのSHA256ハッシュ値を計算
- ファイルの同一性確認や版管理に使用可能

### ⏰ 正確なタイムスタンプ記録
時刻取得の優先順位：
1. **NTPサーバー** (pool.ntp.org) - 最も正確
2. **ローカル時刻** - フォールバック（NTP失敗時）

### 📋 詳細ログ出力
実行時の情報を記録：
- 実行タイムスタンプ
- 時刻取得元（NTP/HTTPS/Local）
- ファイル名
- SHA256ハッシュ値
- 画像サイズ、モード、フォーマット
- フレーム数/バッチサイズ

## インストール

### 1. リポジトリをクローン
```bash
cd ComfyUI/custom_nodes
git clone https://github.com/yourusername/TJ_ComfyUI_HashRecorder.git
```

### 2. 依存関係をインストール
```bash
cd TJ_ComfyUI_HashRecorder
pip install -r requirements.txt
```

または手動で：
```bash
pip install ntplib requests
```

### 3. ComfyUIを再起動

## 使い方

### ノード名
**"Load Image (Hash + Timestamp)"**

### 入力
| パラメータ | 型 | デフォルト | 説明 |
|-----------|-----|-----------|------|
| image | FILE | - | 読み込む画像ファイル（必須） |
| ntp_server | STRING | pool.ntp.org | NTPサーバーのホスト名（オプション） |
| https_time_url | STRING | https://worldtimeapi.org/api/ip | HTTPS時刻API URL（オプション） |

### 出力
| 出力名 | 型 | 説明 |
|-------|-----|------|
| IMAGE | IMAGE | 読み込んだ画像（RGB、0.0-1.0正規化） |
| MASK | MASK | アルファチャンネルから抽出したマスク |
| SHA256 | STRING | ファイルのSHA256ハッシュ値（64文字） |
| TIMESTAMP | STRING | 実行時刻（ISO 8601形式） |
| LOG | STRING | 詳細な実行ログ（複数行） |

### ワークフロー例

```
LoadImageWithHashAndTimestamp
├─ IMAGE → ImageProcessing
├─ MASK → MaskProcessing
├─ SHA256 → ShowText（表示用）
├─ TIMESTAMP → ShowText（表示用）
└─ LOG → SaveText（ログ保存用）
```

## ログ出力例

```
Load Image Execution Log
==================================================
Timestamp: 2026-02-02T00:25:15.507568+00:00
Time Source: NTP (pool.ntp.org)
File: example_image.png
SHA256: 3a7bd3e2360a3d29eea436fcfb7e44c735d117c42d1c1835420b6b9942dd4f1b
Image Size: 1024x768
Image Mode: RGB
Image Format: PNG
Frames/Batch: 1
Output Shape: [1, 768, 1024, 3]
==================================================
```

## 技術仕様

### 互換性
- **ComfyUI**: 最新版で動作確認済み
- **Python**: 3.8以上
- **PyTorch**: 1.x / 2.x

### 依存関係
#### 必須
- `torch`
- `numpy`
- `Pillow`
- `hashlib` (標準ライブラリ)
- `datetime` (標準ライブラリ)

#### オプション（NTP時刻同期機能用）
- `ntplib` - NTP時刻同期

※ ntplib がない場合はローカル時刻を使用します

## テスト

セルフテストスクリプトを実行：

```bash
python test_node.py
```

テスト内容：
- ✅ 必要なモジュールのインポート
- ✅ 時刻取得機能（NTP/HTTPS/Local）
- ✅ SHA256ハッシュ計算
- ✅ 画像処理（RGB/RGBA）
- ✅ ノード構造の検証

## トラブルシューティング

### NTP時刻が取得できない
→ ファイアウォール設定を確認してください（UDPポート123）。ローカル時刻にフォールバックします。

### 画像が読み込めない
→ ファイルがComfyUIの入力ディレクトリ（`ComfyUI/input`）にあるか確認してください。

## ライセンス

MIT License

## 作者

TJ

## 変更履歴

### v1.0.0 (2026-02-02)
- 初回リリース
- LoadImageノードベースの実装
- SHA256ハッシュ出力機能
- NTP/HTTPS時刻同期機能
- 詳細ログ出力機能
