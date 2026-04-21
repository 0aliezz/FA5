import json
import os
import requests
import re
import datetime
import time
import sqlite3
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

DB_FILE = os.path.join(BASE_DIR, "knowledge.db")

class FinancialResearchAssistant:
    """
    企业运营与投研决策智能体
    具备多源数据研判、财务诊断、归因核验、自主记忆与策略演进能力
    (内置 Neuro-Symbolic 神经符号架构防幻觉运算机制，并支持环境变量动态读Key)
    """
    def __init__(self):
        self.API_KEY = os.getenv("DEEPSEEK_API_KEY")
        self.MODEL_URL = "https://api.deepseek.com/v1/chat/completions"
        self.MODEL_NAME = "deepseek-chat"
        self.last_feed_result = ""
        self.init_database()
        self.db = self.load_from_db()

    def init_database(self):
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('''
        CREATE TABLE IF NOT EXISTS core_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            update_time TEXT NOT NULL
        )''')

        c.execute('''
        CREATE TABLE IF NOT EXISTS analysis_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_name TEXT,
            trend TEXT,
            suggestion TEXT,
            risk_level TEXT,
            dupont TEXT,
            z_score TEXT,
            diag_summary TEXT,
            attribution TEXT,
            keywords TEXT,
            create_time TEXT NOT NULL
        )''')

        c.execute('''
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            related_record_ids TEXT,
            create_time TEXT NOT NULL
        )''')

        c.execute('''
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            stock TEXT,
            result TEXT,
            reason TEXT,
            note TEXT,
            create_time TEXT NOT NULL
        )''')
        conn.commit()
        conn.close()

    def load_from_db(self):
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        db = {
            "coreMemory": "核心策略：聚焦产业景气度、企业盈利质量与现金流安全边际。",
            "current": {
                "trend": "待数据接入",
                "suggestion": "请在工作台输入数据以启动分析",
                "score": 0,
                "riskLevel": "未评估"
            },
            "diag_results": {"dupont": {}, "z_score": "N/A", "summary": "暂无诊断总结，请先输入数据分析。"},
            "attribution": [],
            "riskRadar": [],
            "archive": [],
            "decisions": []
        }

        c.execute("SELECT content FROM core_memory ORDER BY id DESC LIMIT 1")
        core = c.fetchone()
        if core:
            db["coreMemory"] = core[0]

        c.execute("SELECT * FROM analysis_records ORDER BY id DESC LIMIT 1")
        record = c.fetchone()
        if record:
            try:
                db["current"] = {
                    "trend": record[2],
                    "suggestion": record[3],
                    "score": 70,
                    "riskLevel": record[4]
                }
                db["diag_results"] = {
                    "dupont": json.loads(record[5]) if record[5] else {},
                    "z_score": record[6],
                    "summary": record[7]
                }
                db["attribution"] = json.loads(record[8]) if record[8] else []
            except:
                pass

        c.execute("SELECT id, create_time, source_name, trend FROM analysis_records ORDER BY id DESC")
        archives = c.fetchall()
        db["archive"] = [{"id": a[0], "time": a[1], "source": a[2], "content": a[3]} for a in archives]

        c.execute("SELECT stock, note FROM decisions ORDER BY id DESC")
        decisions = c.fetchall()
        db["decisions"] = [{"stock": s, "note": n} for s, n in decisions]
        conn.close()
        return db

    # 保留方法名，但内部不执行任何保存（防止重复存储）
    def save(self):
        return True

    def _ai_call(self, prompt, system_prompt="你是专业企业运营分析与投研决策系统。", is_json=False):
        if not self.API_KEY:
            print("❌ 致命错误：API_KEY 为空，请检查 .env 文件是否配置正确。")
            return ""

        headers = {
            "Authorization": f"Bearer {self.API_KEY}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.MODEL_NAME,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.1
        }
        if is_json:
            payload["response_format"] = {"type": "json_object"}

        for attempt in range(3):
            try:
                res = requests.post(self.MODEL_URL, headers=headers, json=payload, timeout=120)
                res.raise_for_status()
                content = res.json()["choices"][0]["message"]["content"]
                if is_json:
                    match = re.search(r'\{.*\}', content, re.DOTALL)
                    if match:
                        content = match.group(0)
                    else:
                        raise ValueError("未能解析到 JSON")
                return content.strip()
            except Exception as e:
                print(f"⚠️ API 请求失败 (尝试 {attempt + 1}/3): {e}")
                time.sleep(2)
        return ""

    def extract_keywords(self, text):
        if not text or len(text) < 20:
            return []
        prompt = f'''
从下面文本中提取**投研领域关键词**，只返回逗号分隔的词汇，不要解释：
1. 公司名、行业、产品、财务指标、风险点、趋势
文本：{text}
'''
        res = self._ai_call(prompt, system_prompt="提取关键词，极简输出")
        return [k.strip() for k in res.split(",") if k.strip()]

    def feed(self, data, source_name="输入文本"):
        try:
            if len(data) > 30000:
                data = data[:30000] + "\n\n...[内容截断]..."

            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT stock, note FROM decisions ORDER BY id DESC LIMIT 3")
            past = c.fetchall()
            conn.close()
            past_lessons = [f"{s}：{n}" for s, n in past]
            lessons_context = "\n".join(past_lessons) if past_lessons else "无历史经验"

            system_p = f"""
你是专业的企业运营分析与投研决策系统，基于数据给出严谨研判。
参考历史经验：{lessons_context}
请严格按JSON输出，不含多余内容：
1. trend：趋势研判（专业、严谨）
2. suggestion：决策建议
3. dupont：ROE、销售净利率、资产周转率、权益乘数
4. financial_data：提取计算所需原始指标（total_assets, total_liabilities, working_capital, retained_earnings, ebit, market_value_equity, sales），要求纯数字值，若原文无此指标请严格填 null
5. attribution：分析依据，每条含source与content
6. riskLevel：风险等级（低/中/高）
7. diag_summary：诊断总结（约200字，客观评判健康度与风险）
"""
            raw_res = self._ai_call(f"数据源：{source_name}\n数据：{data}", system_prompt=system_p, is_json=True)
            if not raw_res:
                return False

            try:
                res_data = json.loads(raw_res)
            except json.JSONDecodeError:
                print("❌ AI 返回非合法 JSON。")
                return False

            fin_data = res_data.get("financial_data", {})
            z_score_val = "N/A"
            if isinstance(fin_data, dict):
                try:
                    ta = float(fin_data.get("total_assets"))
                    tl = float(fin_data.get("total_liabilities"))
                    wc = float(fin_data.get("working_capital"))
                    re_earning = float(fin_data.get("retained_earnings"))
                    ebit = float(fin_data.get("ebit"))
                    mve = float(fin_data.get("market_value_equity"))
                    sales = float(fin_data.get("sales"))
                    if ta > 0 and tl > 0:
                        x1 = wc / ta
                        x2 = re_earning / ta
                        x3 = ebit / ta
                        x4 = mve / tl
                        x5 = sales / ta
                        z_val = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 0.999 * x5
                        z_score_val = round(z_val, 2)
                except:
                    z_score_val = "N/A"

            current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            self.db["current"] = {
                "trend": res_data.get("trend", "分析完成"),
                "suggestion": res_data.get("suggestion", "暂无建议"),
                "score": res_data.get("score", 70),
                "riskLevel": res_data.get("riskLevel", "中")
            }
            self.db["diag_results"] = {
                "dupont": res_data.get("dupont", {}),
                "z_score": z_score_val,
                "summary": res_data.get("diag_summary", "分析已完成，暂无总结文本。")
            }
            self.db["attribution"] = res_data.get("attribution", [])
            self.db["riskRadar"] = res_data.get("riskRadar", [])

            keywords = self.extract_keywords(res_data.get("trend", "") + " " + res_data.get("diag_summary", ""))

            # ========== 只在这里执行一次数据库存储 ==========
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute('''
            INSERT INTO analysis_records (
                source_name, trend, suggestion, risk_level,
                dupont, z_score, diag_summary, attribution,
                keywords, create_time
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                source_name,
                res_data.get("trend", ""),
                res_data.get("suggestion", ""),
                res_data.get("riskLevel", "中"),
                json.dumps(res_data.get("dupont", {})),
                z_score_val,
                res_data.get("diag_summary", ""),
                json.dumps(res_data.get("attribution", [])),
                ",".join(keywords),
                current_time
            ))
            conn.commit()
            conn.close()

            core_prompt = f"根据以下趋势提炼长期核心策略：{res_data.get('trend')}"
            self.db["coreMemory"] = self._ai_call(core_prompt, system_prompt="提炼100字内核心策略")
            self.db = self.load_from_db()

            # 立刻显示，不消失
            self.last_feed_result = "数据已储存在数据库"
            return True

        except Exception as e:
            print(f"❌ Feed 抛出异常: {e}")
            return False

    def search_related_records(self, query, limit=5):
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        keywords = self.extract_keywords(query)
        kw_cond = " OR ".join(["keywords LIKE ?" for _ in keywords]) if keywords else "1=1"
        params = [f"%{k}%" for k in keywords] + [limit]
        sql = f"SELECT id, trend, suggestion, diag_summary, risk_level FROM analysis_records WHERE {kw_cond} ORDER BY id DESC LIMIT ?"
        c.execute(sql, params)
        rows = c.fetchall()
        conn.close()
        return rows

    def chat(self, query):
        current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        related = self.search_related_records(query)
        related_text = "\n".join([f"- {r[1]} | {r[3]}" for r in related]) if related else "无相关历史"
        context = f"""
核心策略：{self.db['coreMemory']}
当前研判：{self.db['current']['trend']}
相关历史分析：{related_text}
"""
        system_p = "你是专业投研决策系统。问题模糊请引导方向；问题清晰请严谨回答。基于历史数据回答，更精准。"
        ans = self._ai_call(f"{context}\n问题：{query}", system_prompt=system_p)

        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('''
        INSERT INTO chat_history (question, answer, related_record_ids, create_time)
        VALUES (?, ?, ?, ?)
        ''', (query, ans, ",".join([str(r[0]) for r in related]), current_time))
        conn.commit()
        conn.close()
        return ans if ans else "系统网络拥堵，请稍后再试"

    def feedback(self, stock, res, reason):
        try:
            note = self._ai_call(f"标的：{stock}，结果：{res}，原因：{reason}，提炼1条分析经验", system_prompt="总结投资反思，简洁专业")
            current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute('''
            INSERT INTO decisions (stock, result, reason, note, create_time)
            VALUES (?, ?, ?, ?, ?)
            ''', (stock, res, reason, note, current_time))
            conn.commit()
            conn.close()
            return note
        except:
            return "记录失败"

    # ========== 新增：删除单条分析记录 ==========
    def delete_single_record(self, record_id):
        try:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("DELETE FROM analysis_records WHERE id = ?", (record_id,))
            conn.commit()
            conn.close()
            self.db = self.load_from_db()
            return True
        except:
            return False
