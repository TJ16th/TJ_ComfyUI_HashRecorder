# TJ ComfyUI Hash Recorder

**English** | [日本語](#日本語版)

## Overview

A ComfyUI custom node collection designed to **protect AI-generated content copyright** by providing cryptographic proof of creative process, trial-and-error evidence, and source image verification.

### Why This Matters

In the current legal landscape surrounding AI-generated content:

1. **Creative Originality**: Courts increasingly require evidence of human creative input and iterative refinement in AI workflows
2. **Trial-and-Error Documentation**: Proving the creative process through workflow history strengthens copyright claims
3. **Source Verification**: Demonstrating that reference images are legitimate (not infringing) protects against copyright challenges
4. **Tamper-Proof Records**: Blockchain-inspired chain hashing ensures evidence integrity

This toolkit enables artists and creators to build **legally defensible documentation** of their AI-assisted creative work directly within ComfyUI.

---

## Features

### 📥 **LoadImageWithHashAndTimestamp**
- Loads images with comprehensive metadata logging
- **SHA256 hash** for each input image (proves exact source file)
- **NTP-synchronized timestamp** (proves when work was created)
- **System information** (machine, user, OS) for audit trail
- Markdown format output for human readability

**Use Case**: Document all reference images used in your workflow with cryptographic proof of their contents and timestamps.

---

### 💾 **SaveImageWithMetadata**
- Saves images with embedded workflow JSON (like ComfyUI's SaveImage)
- Generates **SHA256 hash** of saved files
- Captures **creation timestamp** with NTP sync
- Exports **workflow JSON** for reproducibility
- UI preview support

**Use Case**: Every generated image includes proof of the workflow that created it, establishing creative process documentation.

---

### 📊 **CombineHashRecords**
- Aggregates logs from multiple images (up to 10) and system info
- **Markdown report** generation (human-readable)
- **SQLite database** storage (machine-readable)
- **Chain hashing** (blockchain-inspired tamper detection)
  - Each session references the previous session's hash
  - Any alteration breaks the chain, proving tampering
- Stores workflow JSON in database

**Use Case**: Create comprehensive, tamper-evident records of entire creative sessions spanning multiple iterations.

---

### 🔍 **ViewHashRecords**
- Read and visualize database records
- **5 view modes**:
  1. `latest_sessions` - Quick session overview
  2. `all_images` - Image list with hashes
  3. `chain_verification` - Tamper detection audit
  4. `session_details` - Full session info (workflow preview)
  5. `session_details_full` - Complete workflow JSON export

**Use Case**: Generate audit reports for copyright verification or legal proceedings.

---

### ℹ️ **SystemInformation**
- Captures machine name, username, OS, Python version
- Provides context for where/when work was created

**Use Case**: Establish chain of custody for creative work

---

## Installation

1. Navigate to ComfyUI custom nodes directory:
   ```bash
   cd ComfyUI/custom_nodes/
   ```

2. Clone this repository:
   ```bash
   git clone https://github.com/TJ16th/TJ_ComfyUI_HashRecorder.git
   ```

3. Install dependencies:
   ```bash
   cd TJ_ComfyUI_HashRecorder
   pip install -r requirements.txt
   ```

4. Restart ComfyUI

---

## Quick Start

### Basic Workflow for Copyright Protection

```
[LoadImageWithHashAndTimestamp] → (LOG) → [CombineHashRecords]
                    ↓                              ↓
                 (IMAGE)                    (MARKDOWN_REPORT)
                    ↓                              ↓
            [Your AI Workflow]              (DB_PATH + CHAIN_HASH)
                    ↓
       [SaveImageWithMetadata] → (WORKFLOW_JSON) → [CombineHashRecords]
                    ↓
            (Saved Images)
```

### Viewing Records

```
[ViewHashRecords] → (view_mode: session_details_full)
         ↓
  Complete audit trail with workflow JSON
```

---

## Workflow Example

![Workflow Diagram](workflow.png)

*Example workflow demonstrating the integration of all nodes for comprehensive copyright protection.*

---

## Legal Use Cases

### 1. **Proving Creative Originality**
- **Evidence**: Chain of workflow iterations showing trial-and-error
- **Proof**: Timestamped logs of parameter adjustments, model changes, prompt refinements
- **Benefit**: Demonstrates human creative input beyond mere "button pressing"

### 2. **Defending Against Copyright Claims**
- **Evidence**: SHA256 hashes of all reference images with acquisition timestamps
- **Proof**: Source images are legitimate (purchased stock photos, own photography, public domain)
- **Benefit**: Refutes claims that infringing material was used as input

### 3. **Establishing Prior Art**
- **Evidence**: NTP-synchronized timestamps proving creation date
- **Proof**: Blockchain-style chain hashing prevents backdating
- **Benefit**: Priority claims in copyright disputes

### 4. **Portfolio Authentication**
- **Evidence**: Complete workflow JSON embedded in images
- **Proof**: Anyone can verify the exact process that created the image
- **Benefit**: Proves images are your original work (not stolen/traced)

---

## Database Structure

### Tables
- **sessions**: System info, timestamps, session/chain hashes, workflow JSON
- **images**: Filenames, SHA256 hashes, timestamps, image properties
- **chain_log**: Previous hash, current hash, verification status

### Chain Hash Integrity
Each session's hash includes:
- Session data (system info, timestamp, image hashes)
- Previous session's hash

**Verification**: Any alteration to past records changes hashes forward through the chain, proving tampering.

---

## Configuration

### Output Directory
Default: `./hash_records/`
- `markdown/` - Human-readable reports
- `hash_records.db` - SQLite database

### Toggle Options (CombineHashRecords)
- `enable_markdown_output`: enable/disable
- `enable_db_output`: enable/disable

---

## Requirements

- Python 3.8+
- ComfyUI
- ntplib (for time synchronization)
- PIL/Pillow (included with ComfyUI)
- sqlite3 (Python standard library)

---

## FAQ

**Q: Why NTP timestamps instead of local time?**  
A: NTP-synchronized time from external servers provides verifiable proof that timestamps weren't manipulated locally.

**Q: Can I use this in commercial projects?**  
A: Yes. This tool helps you document your creative process and defend your copyright claims.

**Q: What if I don't have internet for NTP?**  
A: The system falls back to local time with a clear marker indicating time source.

**Q: How long should I keep these records?**  
A: Consult a legal professional, but generally: duration of copyright term (70+ years in many jurisdictions).

---

## License

MIT License

---

## Contributing

Issues and pull requests welcome! Focus areas:
- Additional verification methods
- Export formats (PDF reports, etc.)
- Integration with digital signature standards

---

## Disclaimer

This tool provides technical documentation capabilities. It does not constitute legal advice. Consult an intellectual property attorney for legal guidance on copyright protection in your jurisdiction.

---

<a name="日本語版"></a>

# TJ ComfyUI Hash Recorder

[English](#overview) | **日本語**

## 概要

**AI生成コンテンツの著作権保護**を目的とした、暗号学的な創作過程証明、試行錯誤の記録、参照画像検証を提供するComfyUIカスタムノード集です。

### なぜこれが重要か

AI生成コンテンツをめぐる現在の法的状況において：

1. **創作性の証明**: 裁判所はAIワークフローにおける人間の創作的関与と反復的な改良の証拠を求めるケースが増えています
2. **試行錯誤の記録**: ワークフロー履歴を通じて創作過程を証明することで、著作権の主張が強化されます
3. **参照元の検証**: 参照画像が正当なもの（侵害していない）であることを証明し、著作権侵害の主張から保護します
4. **改ざん防止記録**: ブロックチェーン風のチェーンハッシュにより、証拠の完全性を保証します

このツールキットにより、アーティストとクリエイターは、ComfyUI上で直接、AI支援創作作業の**法的に有効な文書**を構築できます。

---

## 機能

### 📥 **LoadImageWithHashAndTimestamp**
- 包括的なメタデータログ付きで画像を読み込み
- 各入力画像の**SHA256ハッシュ**（正確な元ファイルを証明）
- **NTP同期タイムスタンプ**（作成日時を証明）
- **システム情報**（マシン、ユーザー、OS）で監査証跡を構築
- 人間が読めるマークダウン形式で出力

**用途**: ワークフローで使用したすべての参照画像を、その内容とタイムスタンプの暗号学的証明とともに記録。

---

### 💾 **SaveImageWithMetadata**
- ワークフローJSON埋め込み画像保存（ComfyUIのSaveImage互換）
- 保存ファイルの**SHA256ハッシュ**生成
- NTP同期**作成タイムスタンプ**取得
- 再現性のための**ワークフローJSON**エクスポート
- UIプレビュー対応

**用途**: 生成されたすべての画像に、それを作成したワークフローの証明を含め、創作過程の記録を確立。

---

### 📊 **CombineHashRecords**
- 複数画像（最大10枚）とシステム情報のログを集約
- **マークダウンレポート**生成（人間が読める形式）
- **SQLiteデータベース**保存（機械処理可能）
- **チェーンハッシュ**（ブロックチェーン風改ざん検出）
  - 各セッションは前のセッションのハッシュを参照
  - 改ざんするとチェーンが壊れ、不正を証明
- ワークフローJSONをデータベースに保存

**用途**: 複数の反復にまたがる創作セッション全体の、改ざん検出可能な包括的記録を作成。

---

### 🔍 **ViewHashRecords**
- データベースレコードの読み取りと視覚化
- **5つのビューモード**:
  1. `latest_sessions` - セッション概要
  2. `all_images` - ハッシュ付き画像リスト
  3. `chain_verification` - 改ざん検出監査
  4. `session_details` - セッション詳細（ワークフロープレビュー）
  5. `session_details_full` - 完全なワークフローJSONエクスポート

**用途**: 著作権検証や法的手続きのための監査レポートを生成。

---

### ℹ️ **SystemInformation**
- マシン名、ユーザー名、OS、Pythonバージョンを取得
- 作業が作成された場所と時期のコンテキストを提供

**用途**: 創作物の管理の連鎖を確立。

---

## インストール

1. ComfyUIのカスタムノードディレクトリに移動：
   ```bash
   cd ComfyUI/custom_nodes/
   ```

2. このリポジトリをクローン：
   ```bash
   git clone https://github.com/TJ16th/TJ_ComfyUI_HashRecorder.git
   ```

3. 依存関係をインストール：
   ```bash
   cd TJ_ComfyUI_HashRecorder
   pip install -r requirements.txt
   ```

4. ComfyUIを再起動

---

## クイックスタート

### 著作権保護のための基本ワークフロー

```
[LoadImageWithHashAndTimestamp] → (LOG) → [CombineHashRecords]
                    ↓                              ↓
                 (IMAGE)                    (MARKDOWN_REPORT)
                    ↓                              ↓
            [AIワークフロー]                (DB_PATH + CHAIN_HASH)
                    ↓
       [SaveImageWithMetadata] → (WORKFLOW_JSON) → [CombineHashRecords]
                    ↓
            (保存画像)
```

### レコードの閲覧

```
[ViewHashRecords] → (view_mode: session_details_full)
         ↓
  ワークフローJSON付き完全監査証跡
```

---

## ワークフロー例

![ワークフロー図](workflow.png)

*包括的な著作権保護のためのすべてのノードの統合を示すワークフロー例。*

---

## 法的用途

### 1. **創作性の証明**
- **証拠**: 試行錯誤を示すワークフロー反復の連鎖
- **証明**: パラメータ調整、モデル変更、プロンプト改良のタイムスタンプ付きログ
- **利点**: 単なる「ボタン押し」を超えた人間の創作的関与を実証

### 2. **著作権侵害主張からの防御**
- **証拠**: すべての参照画像のSHA256ハッシュと取得タイムスタンプ
- **証明**: 元画像が正当（購入したストックフォト、自分の写真、パブリックドメイン）
- **利点**: 侵害素材を入力として使用したという主張に反論

### 3. **先行技術の確立**
- **証拠**: 作成日を証明するNTP同期タイムスタンプ
- **証明**: ブロックチェーン風チェーンハッシュがバックデート（日付の遡及変更）を防止
- **利点**: 著作権紛争における優先権の主張

### 4. **ポートフォリオの認証**
- **証拠**: 画像に埋め込まれた完全なワークフローJSON
- **証明**: 誰でも画像を作成した正確なプロセスを検証可能
- **利点**: 画像が盗用・トレースではなく、あなたのオリジナル作品であることを証明

---

## データベース構造

### テーブル
- **sessions**: システム情報、タイムスタンプ、セッション/チェーンハッシュ、ワークフローJSON
- **images**: ファイル名、SHA256ハッシュ、タイムスタンプ、画像プロパティ
- **chain_log**: 前のハッシュ、現在のハッシュ、検証状態

### チェーンハッシュの完全性
各セッションのハッシュに含まれるもの：
- セッションデータ（システム情報、タイムスタンプ、画像ハッシュ）
- 前のセッションのハッシュ

**検証**: 過去のレコードへの改ざんは、チェーンを通じてハッシュを変更し、改ざんを証明します。

---

## 設定

### 出力ディレクトリ
デフォルト: `./hash_records/`
- `markdown/` - 人間が読めるレポート
- `hash_records.db` - SQLiteデータベース

### トグルオプション（CombineHashRecords）
- `enable_markdown_output`: 有効/無効
- `enable_db_output`: 有効/無効

---

## 必要要件

- Python 3.8+
- ComfyUI
- ntplib（時刻同期用）
- PIL/Pillow（ComfyUIに含まれる）
- sqlite3（Python標準ライブラリ）

---

## FAQ

**Q: ローカル時刻ではなくNTPタイムスタンプを使う理由は？**  
A: 外部サーバーからのNTP同期時刻は、タイムスタンプがローカルで操作されていないことの検証可能な証明を提供します。

**Q: 商業プロジェクトで使用できますか？**  
A: はい。このツールは創作過程を記録し、著作権主張を防御するのに役立ちます。

**Q: NTP用のインターネット接続がない場合は？**  
A: システムはローカル時刻にフォールバックし、時刻ソースを明確に表示します。

**Q: これらの記録をどのくらい保管すべきですか？**  
A: 法律専門家に相談してください。一般的には著作権保護期間（多くの管轄区域で70年以上）です。

---

## ライセンス

MIT License

---

## 貢献

IssueとPull Requestを歓迎します！注力分野：
- 追加の検証方法
- エクスポート形式（PDFレポートなど）
- デジタル署名標準との統合

---

## 免責事項

このツールは技術文書機能を提供します。法的助言を構成するものではありません。あなたの管轄区域における著作権保護に関する法的ガイダンスについては、知的財産弁護士にご相談ください。

---

## Author

TJ16th

## Repository

https://github.com/TJ16th/TJ_ComfyUI_HashRecorder
