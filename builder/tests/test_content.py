# -*- coding: utf-8 -*-
# content/ 的格式檢查：檔案齊全、來源註記、不含樣式、換色乾淨、測驗格式
import json, re, unittest
from pathlib import Path

# 日文模組的測驗要標日文與讀音，course.js 用 innerHTML 顯示得出來；只放行這幾個標籤
JA_QUIZ_TAGS = re.compile(r'<span lang="ja">|</span>|</?(?:ruby|rt|rp)>')

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / 'content'


def load_modules():
    site = json.loads((CONTENT / 'modules.json').read_text(encoding='utf-8'))
    mods = []
    for entry in site['modules']:
        mod = json.loads((CONTENT / entry['id'] / 'module.json').read_text(encoding='utf-8'))
        mod['id'] = entry['id']
        mods.append(mod)
    return site, mods


class TestContent(unittest.TestCase):
    def test_modules_json(self):
        site, mods = load_modules()
        self.assertTrue(site['site_title'])
        for mod in mods:
            for key in ('title', 'intro', 'kick', 'overview_intro', 'footer_note', 'lessons'):
                self.assertIn(key, mod, mod['id'])

    def test_lesson_files(self):
        _, mods = load_modules()
        for mod in mods:
            for L in mod['lessons']:
                ldir = CONTENT / mod['id'] / L['dir']
                html = (ldir / 'lesson.html').read_text(encoding='utf-8')
                with self.subTest(lesson=str(ldir)):
                    self.assertTrue(html.startswith('<!-- 來源：'), '第一行要是來源註解')
                    self.assertNotIn('<style', html, '內容檔不准帶樣式')
                    for old in ('var(--teal', 'var(--amber', 'var(--brass'):
                        self.assertNotIn(old, html, '換色沒換乾淨：' + old)
                    self.assertIn('class="learn"', html)
                    self.assertIn('class="keys"', html)
                    self.assertTrue((ldir / 'quiz.json').exists())

    def test_quiz_no_raw_html(self):
        """測驗文字由 course.js 用 innerHTML 渲染，裸角括號會被當標籤吃掉、讀者看不見。"""
        import re
        _, mods = load_modules()
        for mod in mods:
            for L in mod['lessons']:
                qf = CONTENT / mod['id'] / L['dir'] / 'quiz.json'
                qs = json.loads(qf.read_text(encoding='utf-8'))['questions']
                for q in qs:
                    for s in [q['q'], q['exp']] + q['opts']:
                        # 閱讀題的題目要放一小段文章，換行只放行 <br>
                        s = re.sub(r'<br>', '', s)
                        if mod.get('lang') == 'ja':
                            # 日文模組的題目要標日文與讀音：只放行這幾個標籤，其他角括號照樣擋
                            s = JA_QUIZ_TAGS.sub('', s)
                        with self.subTest(lesson=str(qf), text=s[:40]):
                            self.assertIsNone(re.search(r'<[a-zA-Z/?]', s),
                                              '角括號要寫成 &lt; &gt;')

    def test_pre_wraps_code(self):
        """程式碼的淺色字與字型掛在 pre code 上；只寫 <pre> 會變成深底深字、看不見。"""
        import re
        _, mods = load_modules()
        for mod in mods:
            for L in mod['lessons']:
                lf = CONTENT / mod['id'] / L['dir'] / 'lesson.html'
                html = lf.read_text(encoding='utf-8')
                for m in re.finditer(r'<pre(?:\s[^>]*)?>\s*(?!<code)', html):
                    with self.subTest(lesson=str(lf), at=m.start()):
                        self.fail('<pre> 裡要包 <code>')

    def test_quiz_format(self):
        _, mods = load_modules()
        for mod in mods:
            for L in mod['lessons']:
                qf = CONTENT / mod['id'] / L['dir'] / 'quiz.json'
                qs = json.loads(qf.read_text(encoding='utf-8'))['questions']
                with self.subTest(lesson=str(qf)):
                    # 任務 3 補完題後把下限改成 5（規格：每課 5〜10 題）
                    self.assertTrue(5 <= len(qs) <= 10, '規格要求每課 5〜10 題，目前 %d 題' % len(qs))
                    for q in qs:
                        self.assertTrue(q['q'].strip())
                        self.assertTrue(q['exp'].strip())
                        self.assertGreaterEqual(len(q['opts']), 3)
                        self.assertTrue(all(o.strip() for o in q['opts']))

    def test_k8s_migration_details(self):
        _, mods = load_modules()
        k8s = [m for m in mods if m['id'] == 'k8s'][0]
        # 遷移驗證已完成；下限守住既有課數，允許 /add-note 之後加課
        self.assertGreaterEqual(len(k8s['lessons']), 13)
        read = lambda d: (CONTENT / 'k8s' / d / 'lesson.html').read_text(encoding='utf-8')
        # 修字有帶到、圖有搬對位子（對應 rescue/build_spa.py 的加工）
        self.assertIn('〈Service：找路〉要講的 Service 背後的執行者', read('07-cluster-brain'))
        self.assertIn('（v1.24，2022 年）', read('06-pod-node'))
        self.assertIn('Gateway API', read('10-ingress'))
        self.assertIn('Kubernetes 的核心迴圈', read('05-why-k8s'))
        self.assertNotIn('Kubernetes 的核心迴圈', read('08-deployment'))
        self.assertIn('ReplicaSet', read('08-deployment'))

    def test_database_module(self):
        site, mods = load_modules()
        self.assertIn('database', [m['id'] for m in mods])
        database = [m for m in mods if m['id'] == 'database'][0]
        # Redis 的分散式鎖課併進資料庫模組；下限守住既有課數，允許 /add-note 之後加課
        self.assertGreaterEqual(len(database['lessons']), 5)
        lock_lesson = [L for L in database['lessons'] if L['dir'] == '05-distributed-lock'][0]
        html = (CONTENT / 'database' / lock_lesson['dir'] / 'lesson.html').read_text(encoding='utf-8')
        self.assertNotIn('KPI', html, '公司內容不上站')
        self.assertNotIn('CLAUDE.md', html)
        self.assertNotIn('class="tag"', html, '段落標籤要換成全站的 era')
        self.assertNotIn('<h2', html, '段落標題要換成全站的 h3.head')
        self.assertGreaterEqual(html.count('<section'), 9)
        self.assertIn('SET', html)          # 指令那段還在
        self.assertIn('fencing token', html)  # 遞增編號那段還在


if __name__ == '__main__':
    unittest.main()
