"""
ComfyUI Custom Node: LoadImage with Hash and Timestamp
画像読み込み + SHA256ハッシュ + タイムスタンプ記録ノード
"""

import os
import hashlib
import socket
import platform
import sqlite3
import json
from datetime import datetime, timezone
import numpy as np
import torch
from PIL import Image, ImageOps, ImageSequence

# ComfyUI dependencies
import folder_paths
import node_helpers

# Optional dependency for NTP time sync
try:
    import ntplib
    HAS_NTPLIB = True
except ImportError:
    HAS_NTPLIB = False
    print("[LoadImageWithHashAndTimestamp] Warning: ntplib not installed. Will use local time.")


class LoadImageWithHashAndTimestamp:
    """
    画像を読み込み、SHA256ハッシュと正確なタイムスタンプを記録するノード
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        input_dir = folder_paths.get_input_directory()
        files = [f for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]
        files = folder_paths.filter_files_content_types(files, ["image"])
        return {
            "required": {
                "image": (sorted(files), {"image_upload": True}),
            },
            "optional": {
                "ntp_server": ("STRING", {"default": "pool.ntp.org"}),
            }
        }

    CATEGORY = "TJnodes/HashRecorder"
    RETURN_TYPES = ("IMAGE", "MASK", "STRING")
    RETURN_NAMES = ("IMAGE", "MASK", "LOG")
    FUNCTION = "load_image"
    
    def load_image(self, image, ntp_server="pool.ntp.org"):
        """画像を読み込み、メタデータログを生成"""
        
        # 1. 時刻取得
        timestamp, time_source = self._get_accurate_time(ntp_server)
        local_time = datetime.now(timezone.utc).isoformat()
        
        # 2. ファイルパス取得
        image_path = folder_paths.get_annotated_filepath(image)
        
        # 3. SHA256ハッシュ計算
        file_hash = self._calculate_hash(image_path)
        
        # 4. 画像読み込み
        img = node_helpers.pillow(Image.open, image_path)
        output_image, output_mask = self._process_image(img)
        
        # 5. ログ生成
        log = self._generate_log(timestamp, time_source, local_time, image_path, image, file_hash, img, output_image)
        
        # 6. 返り値（画像、マスク、ログ）
        return (output_image, output_mask, log)
    
    def _get_accurate_time(self, ntp_server):
        """NTP → ローカルの順で時刻を取得"""
        
        # 1. NTP試行
        if HAS_NTPLIB:
            try:
                client = ntplib.NTPClient()
                response = client.request(ntp_server, timeout=5)
                timestamp = datetime.fromtimestamp(response.tx_time, timezone.utc)
                time_source = f"NTP ({ntp_server})"
                return timestamp.isoformat(), time_source
            except Exception as e:
                ntp_error = str(e)
                # NTP失敗時はローカル時刻にフォールバック
                timestamp = datetime.now(timezone.utc).isoformat()
                time_source = f"Local (NTP failed: {ntp_error[:40]})"
                return timestamp, time_source
        else:
            # ntplib がない場合はローカル時刻のみ
            timestamp = datetime.now(timezone.utc).isoformat()
            time_source = "Local (ntplib not installed)"
            return timestamp, time_source
    
    def _calculate_hash(self, image_path):
        """SHA256ハッシュを計算"""
        m = hashlib.sha256()
        with open(image_path, 'rb') as f:
            m.update(f.read())
        return m.digest().hex()
    
    def _process_image(self, img):
        """純正LoadImageと同じ画像処理"""
        output_images = []
        output_masks = []
        w, h = None, None
        
        for i in ImageSequence.Iterator(img):
            i = node_helpers.pillow(ImageOps.exif_transpose, i)
            
            if i.mode == 'I':
                i = i.point(lambda i: i * (1 / 255))
            image = i.convert("RGB")
            
            if len(output_images) == 0:
                w = image.size[0]
                h = image.size[1]
            
            if image.size[0] != w or image.size[1] != h:
                continue
            
            image = np.array(image).astype(np.float32) / 255.0
            image = torch.from_numpy(image)[None,]
            
            if 'A' in i.getbands():
                mask = np.array(i.getchannel('A')).astype(np.float32) / 255.0
                mask = 1. - torch.from_numpy(mask)
            elif i.mode == 'P' and 'transparency' in i.info:
                mask = np.array(i.convert('RGBA').getchannel('A')).astype(np.float32) / 255.0
                mask = 1. - torch.from_numpy(mask)
            else:
                mask = torch.zeros((64, 64), dtype=torch.float32, device="cpu")
            
            output_images.append(image)
            output_masks.append(mask.unsqueeze(0))
            
            if img.format == "MPO":
                break
        
        if len(output_images) > 1:
            output_image = torch.cat(output_images, dim=0)
            output_mask = torch.cat(output_masks, dim=0)
        else:
            output_image = output_images[0]
            output_mask = output_masks[0]
        
        return output_image, output_mask
    
    def _generate_log(self, timestamp, time_source, local_time, file_path, filename, file_hash, img, output_image):
        """詳細なログをマークダウン形式で生成"""
        # システム情報を取得
        machine_name = socket.gethostname()
        username = os.getenv('USERNAME', 'Unknown')
        platform_info = platform.platform()
        
        log_lines = [
            "# Image Load Log",
            "",
            "## System Information",
            f"- **Machine**: {machine_name}",
            f"- **User**: {username}",
            f"- **Platform**: {platform_info}",
            "",
            "## Time Information",
            f"- **NTP Timestamp**: {timestamp}",
            f"- **Local Timestamp**: {local_time}",
            f"- **Time Source**: {time_source}",
            "",
            "## File Information",
            f"- **Filename**: {filename}",
            f"- **Full Path**: {file_path}",
            f"- **SHA256**: `{file_hash}`",
            "",
            "## Image Information",
            f"- **Size**: {img.size[0]}x{img.size[1]}",
            f"- **Mode**: {img.mode}",
            f"- **Format**: {img.format}",
            f"- **Frames/Batch**: {output_image.shape[0]}",
            f"- **Output Shape**: {list(output_image.shape)}",
        ]
        return "\n".join(log_lines)
    
    @classmethod
    def IS_CHANGED(cls, image, **kwargs):
        """ファイルが変更されたかチェック"""
        image_path = folder_paths.get_annotated_filepath(image)
        m = hashlib.sha256()
        with open(image_path, 'rb') as f:
            m.update(f.read())
        return m.digest().hex()
    
    @classmethod
    def VALIDATE_INPUTS(cls, image, **kwargs):
        """入力ファイルのバリデーション"""
        if not folder_paths.exists_annotated_filepath(image):
            return f"Invalid image file: {image}"
        return True


class SystemInformation:
    """
    システム情報を取得・出力するノード
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "optional": {}
        }
    
    CATEGORY = "TJnodes/HashRecorder"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("INFO",)
    FUNCTION = "get_system_info"
    
    def get_system_info(self):
        """システム情報を取得"""
        
        # システム情報を取得
        machine_name = socket.gethostname()
        username = os.getenv('USERNAME', 'Unknown')
        platform_info = platform.platform()
        processor = platform.processor()
        python_version = platform.python_version()
        
        # システムリリース情報
        system = platform.system()
        release = platform.release()
        
        # ローカル時刻
        local_time = datetime.now(timezone.utc).isoformat()
        
        # マークダウン形式のシステム情報
        text_lines = [
            "# System Information",
            "",
            "## Computer",
            f"- **Machine Name**: {machine_name}",
            f"- **Username**: {username}",
            "",
            "## OS Information",
            f"- **System**: {system}",
            f"- **Release**: {release}",
            f"- **Version**: {platform_info}",
            f"- **Processor**: {processor}",
            "",
            "## Environment",
            f"- **Python Version**: {python_version}",
            f"- **Current Time (UTC)**: {local_time}",
        ]
        info_text = "\n".join(text_lines)
        
        return (info_text,)



class CombineHashRecords:
    """
    複数の画像読み込みログとシステム情報を統合してマークダウン形式のレポートを生成するノード
    マークダウンファイルとSQLiteデータベースへの出力をサポート
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "system_info": ("STRING",),
                "output_directory": ("STRING", {"default": "./hash_records"}),
            },
            "optional": {
                "image_log_1": ("STRING", {"default": ""}),
                "image_log_2": ("STRING", {"default": ""}),
                "image_log_3": ("STRING", {"default": ""}),
                "image_log_4": ("STRING", {"default": ""}),
                "image_log_5": ("STRING", {"default": ""}),
                "image_log_6": ("STRING", {"default": ""}),
                "image_log_7": ("STRING", {"default": ""}),
                "image_log_8": ("STRING", {"default": ""}),
                "image_log_9": ("STRING", {"default": ""}),
                "image_log_10": ("STRING", {"default": ""}),
                "workflow_json": ("STRING", {"default": ""}),
                "enable_markdown_output": (["enable", "disable"], {"default": "enable"}),
                "enable_db_output": (["enable", "disable"], {"default": "enable"}),
            }
        }
    
    CATEGORY = "TJnodes/HashRecorder"
    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("MARKDOWN_REPORT", "DB_PATH", "CHAIN_HASH")
    FUNCTION = "combine_records"
    
    def combine_records(self, system_info, output_directory, image_log_1="", image_log_2="", image_log_3="", 
                       image_log_4="", image_log_5="", image_log_6="", image_log_7="", 
                       image_log_8="", image_log_9="", image_log_10="", workflow_json="",
                       enable_markdown_output="enable", enable_db_output="enable"):
        """複数のログを統合してマークダウン形式のレポートを生成し、DB/ファイルに保存"""
        
        # 画像ログをリストに集約（空でないもののみ）
        image_logs = [
            image_log_1, image_log_2, image_log_3, image_log_4, image_log_5,
            image_log_6, image_log_7, image_log_8, image_log_9, image_log_10
        ]
        image_logs = [log for log in image_logs if log.strip()]
        
        # システム情報をパース
        system_lines = system_info.strip().split('\n')
        system_dict = self._parse_system_info(system_lines)
        
        # タイムスタンプ生成
        current_time = datetime.now(timezone.utc)
        timestamp_iso = current_time.isoformat()
        
        # 画像情報をパース
        image_data_list = [self._parse_image_log(log) for log in image_logs]
        
        # マークダウンレポート生成
        report_lines = [
            "# Processing Report",
            f"Generated: {timestamp_iso}",
            "",
        ]
        
        # システム情報セクション
        report_lines.extend([
            "## System Information",
            f"- **Machine**: {system_dict.get('machine_name', 'Unknown')}",
            f"- **User**: {system_dict.get('username', 'Unknown')}",
            f"- **OS**: {system_dict.get('system', 'Unknown')}",
            f"- **Platform**: {system_dict.get('version', 'Unknown')}",
            "",
        ])
        
        # 画像処理セクション
        if image_data_list:
            report_lines.extend([
                f"## Processed Images ({len(image_data_list)} file{'s' if len(image_data_list) != 1 else ''})",
                "",
            ])
            
            for idx, image_dict in enumerate(image_data_list, 1):
                report_lines.extend([
                    f"### {idx}. {image_dict.get('filename', f'Image {idx}')}",
                    f"- **Timestamp (NTP)**: {image_dict.get('ntp_timestamp', 'N/A')}",
                    f"- **Timestamp (Local)**: {image_dict.get('local_timestamp', 'N/A')}",
                    f"- **Time Source**: {image_dict.get('time_source', 'N/A')}",
                    f"- **SHA256**: `{image_dict.get('sha256', 'N/A')}`",
                    f"- **Size**: {image_dict.get('image_size', 'N/A')}",
                    f"- **Mode**: {image_dict.get('image_mode', 'N/A')}",
                    f"- **Format**: {image_dict.get('image_format', 'N/A')}",
                    f"- **Path**: `{image_dict.get('full_path', 'N/A')}`",
                    "",
                ])
        else:
            report_lines.extend([
                "## Processed Images",
                "No images processed.",
                "",
            ])
        
        # ワークフローJSON情報を追加
        if workflow_json.strip():
            workflow_size = len(workflow_json)
            report_lines.extend([
                "## Workflow Information",
                f"- **Workflow JSON Size**: {workflow_size} bytes",
                f"- **Workflow Embedded**: Yes",
                "",
            ])
        
        markdown_report = "\n".join(report_lines)
        
        # 出力ディレクトリ作成
        os.makedirs(output_directory, exist_ok=True)
        
        # チェーンハッシュ計算用データ
        session_data = {
            "timestamp": timestamp_iso,
            "machine_name": system_dict.get('machine_name', 'Unknown'),
            "username": system_dict.get('username', 'Unknown'),
            "os_info": system_dict.get('system', 'Unknown'),
            "python_version": system_dict.get('python_version', 'Unknown'),
            "image_count": len(image_data_list),
            "image_hashes": [img.get('sha256', '') for img in image_data_list]
        }
        session_hash = self._calculate_session_hash(session_data)
        
        db_path = ""
        chain_hash = ""
        
        # データベース出力
        if enable_db_output == "enable":
            db_path = os.path.join(output_directory, "hash_records.db")
            chain_hash = self._save_to_database(db_path, system_dict, image_data_list, session_data, session_hash, timestamp_iso, workflow_json)
        
        # マークダウンファイル出力
        if enable_markdown_output == "enable":
            markdown_dir = os.path.join(output_directory, "markdown")
            os.makedirs(markdown_dir, exist_ok=True)
            timestamp_filename = current_time.strftime("%Y%m%d_%H%M%S")
            markdown_path = os.path.join(markdown_dir, f"report_{timestamp_filename}.md")
            
            # チェーンハッシュ情報を追加
            markdown_with_hash = markdown_report + f"\n---\n\n**Session Hash**: `{session_hash}`\n"
            if chain_hash:
                markdown_with_hash += f"**Chain Hash**: `{chain_hash}`\n"
            
            with open(markdown_path, 'w', encoding='utf-8') as f:
                f.write(markdown_with_hash)
        
        return (markdown_report, db_path, chain_hash)
    
    def _parse_system_info(self, lines):
        """システム情報テキストをパース（マークダウン形式対応）"""
        info = {}
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # "- **Key**: Value"形式
            if "- **" in line and "**: " in line:
                # "- **Key**: Value" をパース
                parts = line.split("**: ", 1)
                if len(parts) == 2:
                    key = parts[0].replace("- **", "").strip().lower().replace(" ", "_")
                    value = parts[1].strip()
                    info[key] = value
            elif ": " in line:
                # 通常の形式
                key, value = line.split(": ", 1)
                key = key.strip().lower().replace(" ", "_")
                info[key] = value.strip()
        
        return info
    
    def _parse_image_log(self, log):
        """画像ログテキストをパース（マークダウン形式対応）"""
        image_info = {}
        lines = log.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # "- **Key**: Value"形式
            if "- **" in line and "**: " in line:
                # "- **Key**: Value" をパース
                parts = line.split("**: ", 1)
                if len(parts) == 2:
                    key = parts[0].replace("- **", "").strip().lower()
                    value = parts[1].strip().strip('`')
                    
                    # キーマッピング
                    if "filename" in key:
                        image_info['filename'] = value
                    elif "full path" in key:
                        image_info['full_path'] = value
                    elif "sha256" in key:
                        image_info['sha256'] = value
                    elif "local timestamp" in key:
                        image_info['local_timestamp'] = value
                    elif "ntp timestamp" in key:
                        image_info['ntp_timestamp'] = value
                    elif "timestamp (utc)" in key or key == "timestamp":
                        image_info['ntp_timestamp'] = value
                    elif "time source" in key:
                        image_info['time_source'] = value
                    elif "size" in key:
                        image_info['image_size'] = value
                    elif "mode" in key:
                        image_info['image_mode'] = value
                    elif "format" in key:
                        image_info['image_format'] = value
        
        return image_info
    
    def _calculate_session_hash(self, session_data):
        """セッションデータのハッシュを計算"""
        data_string = json.dumps(session_data, sort_keys=True)
        return hashlib.sha256(data_string.encode('utf-8')).hexdigest()
    
    def _save_to_database(self, db_path, system_dict, image_data_list, session_data, session_hash, timestamp_iso, workflow_json=""):
        """SQLiteデータベースに保存してチェーンハッシュを返す"""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # テーブル作成
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                machine_name TEXT,
                username TEXT,
                os_info TEXT,
                python_version TEXT,
                previous_session_hash TEXT,
                session_hash TEXT,
                workflow_json TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER,
                filename TEXT,
                full_path TEXT,
                sha256 TEXT,
                ntp_timestamp TEXT,
                local_timestamp TEXT,
                time_source TEXT,
                image_size TEXT,
                image_mode TEXT,
                image_format TEXT,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chain_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER,
                record_timestamp TEXT,
                combined_data_hash TEXT,
                previous_hash TEXT,
                chain_hash TEXT,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
        ''')
        
        # 前回のセッションハッシュを取得
        cursor.execute('SELECT session_hash FROM sessions ORDER BY id DESC LIMIT 1')
        last_row = cursor.fetchone()
        previous_session_hash = last_row[0] if last_row else "0" * 64
        
        # セッション挿入
        cursor.execute('''
            INSERT INTO sessions (timestamp, machine_name, username, os_info, python_version, previous_session_hash, session_hash, workflow_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            timestamp_iso,
            system_dict.get('machine_name', 'Unknown'),
            system_dict.get('username', 'Unknown'),
            system_dict.get('system', 'Unknown'),
            system_dict.get('python_version', 'Unknown'),
            previous_session_hash,
            session_hash,
            workflow_json if workflow_json else None
        ))
        session_id = cursor.lastrowid
        
        # 画像データ挿入
        for image_dict in image_data_list:
            cursor.execute('''
                INSERT INTO images (session_id, filename, full_path, sha256, ntp_timestamp, local_timestamp, time_source, image_size, image_mode, image_format)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                session_id,
                image_dict.get('filename', ''),
                image_dict.get('full_path', ''),
                image_dict.get('sha256', ''),
                image_dict.get('ntp_timestamp', ''),
                image_dict.get('local_timestamp', ''),
                image_dict.get('time_source', ''),
                image_dict.get('image_size', ''),
                image_dict.get('image_mode', ''),
                image_dict.get('image_format', '')
            ))
        
        # チェーンハッシュ計算（前回のチェーンハッシュを取得）
        cursor.execute('SELECT chain_hash FROM chain_log ORDER BY id DESC LIMIT 1')
        last_chain_row = cursor.fetchone()
        previous_chain_hash = last_chain_row[0] if last_chain_row else "0" * 64
        
        # 新しいチェーンハッシュ = SHA256(session_hash + previous_chain_hash)
        chain_data = session_hash + previous_chain_hash
        chain_hash = hashlib.sha256(chain_data.encode('utf-8')).hexdigest()
        
        # チェーンログ挿入
        cursor.execute('''
            INSERT INTO chain_log (session_id, record_timestamp, combined_data_hash, previous_hash, chain_hash)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            session_id,
            timestamp_iso,
            session_hash,
            previous_chain_hash,
            chain_hash
        ))
        
        conn.commit()
        conn.close()
        
        return chain_hash


class ViewHashRecords:
    """
    SQLiteデータベースからハッシュレコードを読み取り、マークダウン形式で表示するノード
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "db_path": ("STRING", {"default": "./hash_records/hash_records.db"}),
            },
            "optional": {
                "record_limit": ("INT", {"default": 10, "min": 1, "max": 100}),
                "view_mode": (["latest_sessions", "all_images", "chain_verification", "session_details", "session_details_full"], 
                              {"default": "latest_sessions"}),
            }
        }
    
    CATEGORY = "TJnodes/HashRecorder"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("VIEW_RESULT",)
    FUNCTION = "view_records"
    
    def view_records(self, db_path, record_limit=10, view_mode="latest_sessions"):
        """データベースからレコードを読み取り、表示"""
        
        # 絶対パスに変換
        if not os.path.isabs(db_path):
            db_path = os.path.abspath(db_path)
        
        # データベースファイルの存在確認
        if not os.path.exists(db_path):
            # より詳細なエラーメッセージ
            cwd = os.getcwd()
            return (f"""# Error - Database Not Found

**Path**: `{db_path}`

**Current Directory**: `{cwd}`

**Possible Solutions**:
1. Run CombineHashRecords node first with DB output enabled
2. Check if the path is correct
3. Use absolute path (e.g., `F:/path/to/hash_records/hash_records.db`)
4. Verify the database was created successfully

**Expected location**: `./hash_records/hash_records.db` relative to ComfyUI root
""",)
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            if view_mode == "latest_sessions":
                result = self._view_latest_sessions(cursor, record_limit)
            elif view_mode == "all_images":
                result = self._view_all_images(cursor, record_limit)
            elif view_mode == "chain_verification":
                result = self._verify_chain(cursor, record_limit)
            elif view_mode == "session_details":
                result = self._view_session_details(cursor, record_limit)
            elif view_mode == "session_details_full":
                result = self._view_session_details(cursor, record_limit, show_full_workflow=True)
            else:
                result = "# Error\n\nInvalid view mode."
            
            conn.close()
            return (result,)
            
        except sqlite3.Error as e:
            return (f"# Database Error\n\n```\n{str(e)}\n```",)
    
    def _view_latest_sessions(self, cursor, limit):
        """最新セッション一覧を表示"""
        cursor.execute('''
            SELECT s.id, s.timestamp, s.machine_name, COUNT(i.id) as image_count, c.chain_hash
            FROM sessions s
            LEFT JOIN images i ON s.id = i.session_id
            LEFT JOIN chain_log c ON s.id = c.session_id
            GROUP BY s.id
            ORDER BY s.id DESC
            LIMIT ?
        ''', (limit,))
        
        sessions = cursor.fetchall()
        
        lines = [
            "# Hash Records - Latest Sessions",
            "",
            f"Showing last {len(sessions)} session(s)",
            "",
            "| ID | Timestamp | Machine | Images | Chain Hash |",
            "|----|-----------|---------|--------|------------|",
        ]
        
        for session_id, timestamp, machine, img_count, chain_hash in sessions:
            chain_short = chain_hash[:12] + "..." if chain_hash else "N/A"
            lines.append(f"| {session_id} | {timestamp[:19]} | {machine} | {img_count} | `{chain_short}` |")
        
        return "\n".join(lines)
    
    def _view_all_images(self, cursor, limit):
        """最新画像一覧を表示"""
        cursor.execute('''
            SELECT i.session_id, i.filename, i.sha256, i.ntp_timestamp, i.image_size
            FROM images i
            ORDER BY i.id DESC
            LIMIT ?
        ''', (limit,))
        
        images = cursor.fetchall()
        
        lines = [
            "# Hash Records - Latest Images",
            "",
            f"Showing last {len(images)} image(s)",
            "",
            "| Session | Filename | SHA256 | Timestamp | Size |",
            "|---------|----------|--------|-----------|------|",
        ]
        
        for session_id, filename, sha256, timestamp, size in images:
            sha_short = sha256[:12] + "..." if sha256 else "N/A"
            ts_short = timestamp[:19] if timestamp else "N/A"
            lines.append(f"| {session_id} | {filename} | `{sha_short}` | {ts_short} | {size} |")
        
        return "\n".join(lines)
    
    def _verify_chain(self, cursor, limit):
        """チェーン整合性を検証"""
        cursor.execute('''
            SELECT id, session_id, combined_data_hash, previous_hash, chain_hash
            FROM chain_log
            ORDER BY id DESC
            LIMIT ?
        ''', (limit,))
        
        chains = cursor.fetchall()
        
        # 検証
        verified_count = 0
        error_count = 0
        verification_details = []
        
        for i, (chain_id, session_id, combined_hash, prev_hash, stored_chain_hash) in enumerate(chains):
            # チェーンハッシュを再計算
            expected_chain_hash = hashlib.sha256((combined_hash + prev_hash).encode('utf-8')).hexdigest()
            is_valid = (expected_chain_hash == stored_chain_hash)
            
            if is_valid:
                verified_count += 1
                status = "✓"
            else:
                error_count += 1
                status = "✗"
            
            prev_short = prev_hash[:12] + "..." if prev_hash else "N/A"
            chain_short = stored_chain_hash[:12] + "..." if stored_chain_hash else "N/A"
            
            verification_details.append(
                f"| {chain_id} | {session_id} | `{prev_short}` | `{chain_short}` | {status} |"
            )
        
        # 逆順（古い順）に並べ替え
        verification_details.reverse()
        
        status_emoji = "✓" if error_count == 0 else "✗"
        
        lines = [
            "# Chain Verification Report",
            "",
            f"## Status: {status_emoji} {'All chains valid' if error_count == 0 else 'Errors detected!'}",
            "",
            "| Chain ID | Session | Previous Hash | Current Hash | Valid |",
            "|----------|---------|---------------|--------------|-------|",
        ]
        lines.extend(verification_details)
        lines.extend([
            "",
            "---",
            "",
            f"**Total Records**: {len(chains)}",
            f"**Verified**: {verified_count}",
            f"**Errors**: {error_count}",
        ])
        
        return "\n".join(lines)
    
    def _view_session_details(self, cursor, limit, show_full_workflow=False):
        """セッション詳細情報を表示"""
        cursor.execute('''
            SELECT s.id, s.timestamp, s.machine_name, s.username, s.os_info, s.python_version, 
                   s.session_hash, s.workflow_json, c.chain_hash
            FROM sessions s
            LEFT JOIN chain_log c ON s.id = c.session_id
            ORDER BY s.id DESC
            LIMIT ?
        ''', (limit,))
        
        sessions = cursor.fetchall()
        
        if not sessions:
            return "# Session Details\n\nNo sessions found in database."
        
        lines = [
            "# Session Details Report",
            "",
            f"Showing last {len(sessions)} session(s) with full details",
            "",
        ]
        
        for session_id, timestamp, machine, username, os_info, python_ver, session_hash, workflow_json, chain_hash in sessions:
            lines.extend([
                f"## Session {session_id}",
                "",
                "### System Information",
                f"- **Timestamp**: {timestamp}",
                f"- **Machine**: {machine}",
                f"- **User**: {username}",
                f"- **OS**: {os_info}",
                f"- **Python**: {python_ver}",
                "",
                "### Hash Information",
                f"- **Session Hash**: `{session_hash}`",
                f"- **Chain Hash**: `{chain_hash if chain_hash else 'N/A'}`",
                "",
            ])
            
            # 画像情報を取得
            cursor.execute('''
                SELECT filename, full_path, sha256, ntp_timestamp, image_size, image_mode, image_format
                FROM images
                WHERE session_id = ?
                ORDER BY id
            ''', (session_id,))
            
            images = cursor.fetchall()
            
            if images:
                lines.append(f"### Images ({len(images)} file{'s' if len(images) != 1 else ''})")
                lines.append("")
                
                for idx, (filename, full_path, sha256, ntp_ts, img_size, img_mode, img_format) in enumerate(images, 1):
                    lines.extend([
                        f"#### {idx}. {filename}",
                        f"- **Path**: `{full_path}`",
                        f"- **SHA256**: `{sha256}`",
                        f"- **Timestamp**: {ntp_ts}",
                        f"- **Size**: {img_size}",
                        f"- **Mode**: {img_mode}",
                        f"- **Format**: {img_format}",
                        "",
                    ])
            else:
                lines.extend([
                    "### Images",
                    "No images in this session.",
                    "",
                ])
            
            # ワークフロー情報
            if workflow_json:
                wf_size = len(workflow_json)
                lines.extend([
                    "### Workflow Information",
                    f"- **JSON Size**: {wf_size} bytes",
                ])
                
                if show_full_workflow:
                    lines.extend([
                        "",
                        "**Full Workflow JSON**:",
                        "",
                        "```json",
                        workflow_json,
                        "```",
                        "",
                    ])
                else:
                    lines.extend([
                        f"- **Preview**: `{workflow_json[:100]}{'...' if wf_size > 100 else ''}`",
                        "",
                    ])
            
            lines.append("---")
            lines.append("")
        
        return "\n".join(lines)


class SaveImageWithMetadata:
    """
    ComfyUI SaveImage互換ノード + メタデータ出力
    保存画像のハッシュ値、ファイル名、パス、生成時刻を出力
    """
    
    def __init__(self):
        self.output_dir = folder_paths.get_output_directory()
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),
                "filename_prefix": ("STRING", {"default": "ComfyUI"}),
            },
            "optional": {
                "ntp_server": ("STRING", {"default": "pool.ntp.org"}),
            },
            "hidden": {
                "prompt": "PROMPT",
                "extra_pnginfo": "EXTRA_PNGINFO"
            }
        }
    
    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("METADATA_LOG", "FILENAMES", "SAVE_PATH", "HASHES", "WORKFLOW_JSON")
    FUNCTION = "save_images_with_metadata"
    OUTPUT_NODE = True
    CATEGORY = "TJnodes/HashRecorder"
    
    def _get_accurate_time(self, ntp_server):
        """NTP時刻を取得、失敗したらローカル時刻を使用"""
        try:
            ntplib_module = __import__('ntplib')
            client = ntplib_module.NTPClient()
            response = client.request(ntp_server, version=3, timeout=3)
            dt = datetime.fromtimestamp(response.tx_time, tz=timezone.utc)
            return dt.isoformat(), "NTP"
        except Exception:
            dt = datetime.now(timezone.utc)
            return dt.isoformat(), "Local"
    
    def _calculate_hash(self, file_path):
        """ファイルのSHA256ハッシュを計算"""
        sha256 = hashlib.sha256()
        try:
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b''):
                    sha256.update(chunk)
            return sha256.hexdigest()
        except Exception as e:
            return f"Error: {str(e)}"
    
    def save_images_with_metadata(self, images, filename_prefix, ntp_server="pool.ntp.org", prompt=None, extra_pnginfo=None):
        """画像を保存し、メタデータを出力"""
        self.output_dir = folder_paths.get_output_directory()
        
        # NTP時刻を取得
        timestamp, time_source = self._get_accurate_time(ntp_server)
        ntp_datetime = datetime.fromisoformat(timestamp)
        local_datetime = datetime.now(timezone.utc)
        
        # システム情報を取得
        machine_name = socket.gethostname()
        username = os.environ.get('USERNAME', 'Unknown')
        os_info = platform.system()
        python_version = platform.python_version()
        
        saved_files = []
        hashes_dict = {}
        saved_items = []
        
        # ワークフローJSONを準備
        from PIL.PngImagePlugin import PngInfo
        metadata = PngInfo()
        if prompt is not None:
            metadata.add_text("prompt", json.dumps(prompt))
        if extra_pnginfo is not None:
            for key, value in extra_pnginfo.items():
                metadata.add_text(key, json.dumps(value))
        
        # 画像をループ処理
        for i, image_tensor in enumerate(images):
            # テンソルをPIL画像に変換
            image_np = (image_tensor.cpu().numpy() * 255).astype(np.uint8)
            if image_np.shape[-1] == 4:
                pil_image = Image.fromarray(image_np, mode='RGBA')
            else:
                pil_image = Image.fromarray(image_np, mode='RGB')
            
            # ファイル名を生成（タイムスタンプとインデックス付き）
            timestamp_short = ntp_datetime.strftime("%Y%m%d_%H%M%S")
            filename = f"{filename_prefix}_{timestamp_short}_{i:05d}.png"
            file_path = os.path.join(self.output_dir, filename)
            
            # 画像を保存（メタデータ埋め込み）
            pil_image.save(file_path, format='PNG', pnginfo=metadata, compress_level=4)
            
            # ハッシュを計算
            file_hash = self._calculate_hash(file_path)
            file_size = os.path.getsize(file_path)
            image_size = f"{pil_image.width}x{pil_image.height}"
            image_mode = pil_image.mode
            image_format = "PNG"
            
            saved_files.append(filename)
            hashes_dict[filename] = file_hash
            saved_items.append({
                "filename": filename,
                "file_path": file_path,
                "file_hash": file_hash,
                "file_size": file_size,
                "image_size": image_size,
                "image_mode": image_mode,
                "image_format": image_format,
            })
        
        # メタデータログを生成（マークダウン形式）
        metadata_log = f"""# Image Save Metadata Log

## System Information
- **Machine Name**: {machine_name}
- **Username**: {username}
- **OS**: {os_info}
- **Python Version**: {python_version}

## Save Information
- **Timestamp (UTC)**: {timestamp}
- **Time Source**: {time_source}
- **Local Timestamp**: {local_datetime.isoformat()}
- **Filename Prefix**: {filename_prefix}
- **Total Images Saved**: {len(saved_files)}
- **Output Directory**: {self.output_dir}

## Saved Files

"""
        
        for i, item in enumerate(saved_items, 1):
            metadata_log += f"### Image {i}: {item['filename']}\n"
            metadata_log += f"- **Filename**: {item['filename']}\n"
            metadata_log += f"- **Full Path**: {item['file_path']}\n"
            metadata_log += f"- **SHA256**: {item['file_hash']}\n"
            metadata_log += f"- **Image Size**: {item['image_size']}\n"
            metadata_log += f"- **Image Mode**: {item['image_mode']}\n"
            metadata_log += f"- **Image Format**: {item['image_format']}\n"
            metadata_log += f"- **File Size**: {item['file_size']} bytes\n\n"
        
        # ファイル名のCSVを生成
        filenames_csv = ','.join(saved_files)
        
        # JSONハッシュを生成
        hashes_json = json.dumps(hashes_dict, indent=2)
        
        # ワークフローJSONを文字列化
        workflow_json = ""
        if extra_pnginfo is not None and "workflow" in extra_pnginfo:
            workflow_json = json.dumps(extra_pnginfo["workflow"], indent=2)
        elif prompt is not None:
            workflow_json = json.dumps(prompt, indent=2)
        
        # UIに画像を表示するための情報
        ui_images = []
        for filename in saved_files:
            ui_images.append({
                "filename": filename,
                "subfolder": "",
                "type": "output"
            })
        
        return {
            "ui": {"images": ui_images},
            "result": (metadata_log, filenames_csv, self.output_dir, hashes_json, workflow_json)
        }


# ノードマッピング
NODE_CLASS_MAPPINGS = {
    "LoadImageWithHashAndTimestamp": LoadImageWithHashAndTimestamp,
    "SystemInformation": SystemInformation,
    "CombineHashRecords": CombineHashRecords,
    "ViewHashRecords": ViewHashRecords,
    "SaveImageWithMetadata": SaveImageWithMetadata,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "LoadImageWithHashAndTimestamp": "Load Image (Detailed Log)",
    "SystemInformation": "Get System Information",
    "CombineHashRecords": "Combine Hash Records",
    "ViewHashRecords": "View Hash Records",
    "SaveImageWithMetadata": "Save Image (With Metadata)"
}
