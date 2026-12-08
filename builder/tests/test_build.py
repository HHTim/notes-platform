# -*- coding: utf-8 -*-
# 建置結果檢查：檔案齊、模組頁的側邊欄／文章／測驗資料都組對
import json, re, shutil, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'builder'))
import build as builder


class TestBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Path(tempfile.mkdtemp()) / 'dist'
        builder.build(out_dir=cls.out)
        cls.site, cls.mods = builder.load_site(ROOT / 'content')

    def test_output_files(self):
        for name in ('index.html', 'style.css', 'course.js', 'scene.js', 'favicon.svg'):
            self.assertTrue((self.out / name).exists(), name)
        for mod in self.mods:
            self.assertTrue((self.out / mod['id'] / 'index.html').exists(), mod['id'])

    def test_module_page_k8s(self):
        html = (self.out / 'k8s' / 'index.html').read_text(encoding='utf-8')
        k8s = [m for m in self.mods if m['id'] == 'k8s'][0]
        # 側邊欄：總覽 + 錯題區 + 每課
        self.assertEqual(html.count('data-nav='), len(k8s['lessons']) + 2)
        # 分組標題四個都在
        for g in ('歷史：為什麼會有容器', 'DOCKER：一台機器上的事', 'K8S：由小到大', '判斷'):
            self.assertIn(g, html)
        # 每課一篇文章
        for L in k8s['lessons']:
            self.assertIn('<article id="pg-%s"' % L['slug'], html)
        # 測驗資料整包嵌進頁面，抽查第一課第一題
        self.assertIn(json.dumps(k8s['lessons'][0]['quiz'][0]['q'], ensure_ascii=False), html)
        self.assertIn("var MODULE=\"k8s\"", html)
        # 共用樣式與腳本用相對路徑
        self.assertIn('../style.css', html)
        self.assertIn('<script src="../scene.js"></script>', html)   # 課文逐步場景
        self.assertIn('<link rel="icon" type="image/svg+xml" href="../favicon.svg">', html)
        self.assertIn('../course.js', html)
        # 頂欄：回首頁連結與模組下拉選單，選單有全部模組
        self.assertIn('href="../"', html)
        self.assertEqual(html.count('<option'), len(self.mods))
        # 每課的小節目錄與側欄小節都在；錯題區頁殼在
        for L in k8s['lessons']:
            self.assertIn('data-subs="%s"' % L['slug'], html)
            self.assertIn('data-goto="%s-quiz"' % L['slug'], html)
        self.assertIn('<article id="pg-wrong" hidden>', html)

    def test_mix_only_in_english(self):
        en = (self.out / 'english' / 'index.html').read_text(encoding='utf-8')
        self.assertIn('href="#/mix" data-nav="mix"', en)
        self.assertIn('<article id="pg-mix" hidden>', en)
        self.assertIn('id="mixBody"', en)
        m = re.search(r'var MIX=(\{.*?\});', en)
        mix = json.loads(m.group(1))
        self.assertEqual((mix['size'], mix['minutes']), (15, 8))
        self.assertIn('grammar-passive', mix['slugs'])
        self.assertNotIn('english-interview', mix['slugs'])
        k8s = (self.out / 'k8s' / 'index.html').read_text(encoding='utf-8')
        self.assertIn('var MIX=null;', k8s)
        self.assertNotIn('#/mix', k8s)
        self.assertNotIn('pg-mix', k8s)

    def test_no_company_terms(self):
        for page in self.out.rglob('*.html'):
            text_lower = page.read_text(encoding='utf-8').lower()
            self.assertNotIn('kpi', text_lower, str(page))

    def test_progress_key_per_module(self):
        js = (self.out / 'course.js').read_text(encoding='utf-8')
        self.assertIn("'notes-progress:'+MODULE", js)
        self.assertNotIn('k8s-course-done', js)

    def test_sidebar_progress_and_hint(self):
        for mid in ('k8s', 'database'):
            html = (self.out / mid / 'index.html').read_text(encoding='utf-8')
            self.assertIn('id="sideProg"', html, mid)
            self.assertIn('id="syncHint"', html, mid)
            self.assertIn('進度只存在這台裝置', html, mid)

    def test_course_js_hooks(self):
        js = (self.out / 'course.js').read_text(encoding='utf-8')
        self.assertIn('window.NotesCourse', js)
        self.assertIn('notes:progress-saved', js)
        self.assertIn('sideProg', js)
        for s in ('NotesQuiz.afterQuiz', 'NotesQuiz.afterPractice', 'NotesQuiz.remove', 'NotesQuiz.active',
                  "'#/wrong'", 'data-goto', 'IntersectionObserver', '_last'):
            self.assertIn(s, js, s)

    def test_home_page(self):
        html = (self.out / 'index.html').read_text(encoding='utf-8')
        self.assertIn(self.site['site_title'], html)
        for mod in self.mods:
            self.assertIn('href="%s/"' % mod['id'], html)
            self.assertIn('<use href="#ic-%s"/>' % mod['icon'], html)
            self.assertIn(mod['title'], html)
            self.assertIn('data-stat="%s"' % mod['id'], html)
            self.assertIn('共 %d 課' % len(mod['lessons']), html)
        self.assertIn('style.css', html)
        self.assertIn('<link rel="icon" type="image/svg+xml" href="favicon.svg">', html)
        self.assertIn('viewport', html)

    EMOJI = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF\U0001F1E6-\U0001F1FF]')

    def test_no_emoji_in_templates_and_chrome(self):
        """樣板、建置工具、首頁、模組頁的外殼（去掉課文）都不能有 emoji 或 ✓ ✗ ☰ 這類符號"""
        for f in (ROOT / 'builder' / 'templates').iterdir():
            self.assertIsNone(self.EMOJI.search(f.read_text(encoding='utf-8')), f.name)
        self.assertIsNone(self.EMOJI.search((ROOT / 'builder' / 'build.py').read_text(encoding='utf-8')))
        self.assertIsNone(self.EMOJI.search((self.out / 'index.html').read_text(encoding='utf-8')))
        shell = re.sub(r'<article id="pg-[a-z0-9-]+".*?</article>', '',
                       (self.out / 'english' / 'index.html').read_text(encoding='utf-8'), flags=re.S)
        self.assertIsNone(self.EMOJI.search(shell))

    def test_new_palette_only(self):
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        css = re.sub(r'\[(?:fill|stroke)="#[0-9A-Fa-f]{6}"\]', '', css)   # 示意圖對應規則的選擇器要寫出舊色號才抓得到，不算使用
        # 2026-10-13 之前的古銅配色，與 2026-12-02 紙感配色淘汰的白底、墨綠灰、桃橘
        for old in ('#F7F0E3', '#B5730F', '#5E7A9B', 'Chivo', '#233831', '#DEE5DD', '#C5E0D7', '#F29F80', '#F2CEAE'):
            self.assertNotIn(old, css, old)
        for new in ('#A9D9C7', '#FBC580'):   # 薄荷與琥珀兩個記號色兩次改版都留著；其餘新值在 test_paper_palette
            self.assertIn(new, css, new)
        for page in ('index.html', 'english/index.html'):
            self.assertNotIn('Chivo', (self.out / page).read_text(encoding='utf-8'), page)

    def test_formula_wraps_readably(self):
        """公式／流程那一行很多課都很長（最長三百多字），等寬字太寬會在句子中間斷行，要用一般字、靠左"""
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        rule = re.search(r'p\.formula\{[^}]*\}', css).group(0)
        self.assertNotIn('var(--mono)', rule)
        self.assertIn('text-align:left', rule)

    def test_every_css_variable_used_in_content_is_defined(self):
        """課文的示意圖用 var(--名稱) 上色；樣式檔沒定義的名稱會讓圖整塊變黑（2026-10-13 改版踩過）"""
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        defined = set(re.findall(r'(--[a-z0-9-]+)\s*:', css))
        used = set()
        for f in (ROOT / 'content').rglob('lesson.html'):
            html = re.sub(r'<pre.*?</pre>|<code>.*?</code>', '', f.read_text(encoding='utf-8'), flags=re.S)   # 程式碼範例裡的字不算
            used |= set(re.findall(r'var\((--[a-z0-9-]+)', html))
        self.assertEqual(sorted(used - defined), [])

    def test_dark_theme_overrides_every_color(self):
        """暗色要把亮色定義的每個顏色變數都換掉，漏一個就會出現亮底白字這種看不到的組合"""
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        light = re.search(r':root\{(.*?)\}', css, re.S).group(1)
        colors = set(re.findall(r'(--[a-z0-9-]+):#', light))
        dark = re.search(r':root\[data-theme="dark"\]\{(.*?)\}', css, re.S)
        self.assertIsNotNone(dark)
        self.assertEqual(sorted(colors - set(re.findall(r'(--[a-z0-9-]+):', dark.group(1)))), [])
        # 規則裡不能再寫死白字，要用 --on-ink（深色按鈕上的字）
        rules = css[css.index('}') + 1:]
        # 答對、答錯選項的字母圓點底色是亮的薄荷、桃橘，字要用深色
        self.assertIn('.opt.right .l,.dopts li.right .l{background:var(--mint);color:var(--on-ink)}', css)
        self.assertNotIn('color:#FFFFFF', rules)

    def test_paper_palette(self):
        """2026-12-02 紙感配色：底、字、強調色、錯誤色換值，新變數亮暗都有"""
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        light = re.search(r':root\{(.*?)\}', css, re.S).group(1)
        dark = re.search(r':root\[data-theme="dark"\]\{(.*?)\}', css, re.S).group(1)
        for var, val in (('--paper', '#F4EEE4'), ('--surface', '#FAF6EF'), ('--sunk', '#ECE5D9'),
                         ('--line', '#DDD5C7'), ('--ink', '#1F1D1A'), ('--ink2', '#4A4640'), ('--mut', '#857D72'),
                         ('--peach', '#DF6E52'), ('--gold', '#DF6E52'), ('--gold-deep', '#B5452B'),
                         ('--no', '#9E2430'), ('--danger', '#9E2430'), ('--no-soft', '#F3D3CD'),
                         ('--mint-soft', '#E3EFD8'), ('--peach-soft', '#FBDDC2'),
                         ('--violet-soft', '#E9E0F3'), ('--blue-soft', '#DCE7F3'),
                         ('--code', '#E0D6C6'), ('--code-ink', '#2D2B28'), ('--code-text', '#ECE7DF')):
            self.assertIn('%s:%s;' % (var, val), light, var)
        for var in ('--violet-soft', '--blue-soft', '--no-soft', '--shadow-card'):
            self.assertIn(var + ':', dark, var)
        # 暗色下強調色與錯誤色要不同
        d = dict(re.findall(r'(--[a-z0-9-]+):(#[0-9A-Fa-f]{6})', dark))
        self.assertNotEqual(d['--peach'], d['--no'])
        # 答錯用錯誤色，不再借桃橘；字母圓點的字用 --on-ink
        self.assertIn('.opt.wrongpick,.dopts li.wrongpick{background:var(--no-soft);border-color:var(--no)}', css)
        self.assertIn('.opt.wrongpick .l,.dopts li.wrongpick .l{background:var(--no);color:var(--on-ink)}', css)
        self.assertIn('.qq.ng{border-color:var(--no)}', css)   # 答錯那題的外框也用錯誤色

    @staticmethod
    def _lab(hex6):
        """sRGB 色號轉 CIE Lab，算色差用（ΔE 2 左右人眼就難分、10 以上才算得上不同色）"""
        import math
        def lin(c):
            c /= 255
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        r, g, b = (lin(int(hex6[i:i + 2], 16)) for i in (1, 3, 5))
        x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
        y = 0.2126 * r + 0.7152 * g + 0.0722 * b
        z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
        f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
        return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))

    def test_paper_colors_distinguishable(self):
        """2026-12-02 審查：值不同不代表分得出來。該分開的顏色對，色差要夠大"""
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        for theme, pat in (('亮', r':root\{(.*?)\}'), ('暗', r':root\[data-theme="dark"\]\{(.*?)\}')):
            d = dict(re.findall(r'(--[a-z0-9-]+):(#[0-9A-Fa-f]{6})', re.search(pat, css, re.S).group(1)))
            dist = lambda a, b: sum((p - q) ** 2 for p, q in zip(self._lab(d[a]), self._lab(d[b]))) ** .5
            for a, b, floor in (('--gold-deep', '--danger', 15), ('--peach', '--no', 15), ('--code', '--sunk', 5), ('--code', '--paper', 8)):
                self.assertGreaterEqual(dist(a, b), floor, '%s色 %s 與 %s 太像' % (theme, a, b))
        # 練習解說框（底是 --sunk）裡的行內程式碼要換成卡片底，才看得出是一塊
        self.assertIn('.exp code,.dexp code{background:var(--surface)}', css)

    def test_paper_cards_and_mono_labels(self):
        """紙感：卡片有極淡影子、頂欄改細線、編號與標籤用等寬字"""
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        self.assertGreaterEqual(css.count('box-shadow:var(--shadow-card)'), 8)
        self.assertIn('border-bottom:1px solid var(--line)', re.search(r'\.topbar\{[^}]*\}', css).group(0))
        for sel in (r'\.crumb', r'\.era', r'\.sideprog', r'\.learn \.lbl,\.keys \.lbl', r'\.pager a \.dir'):
            rule = re.search(sel + r'\{[^}]*\}', css)
            self.assertIsNotNone(rule, sel)
            self.assertIn('var(--mono)', rule.group(0), sel)

    def test_figures_hardcoded_old_colors_are_remapped(self):
        """課文示意圖裡寫死的舊配色（白底、古銅、灰藍、舊墨色），樣式要逐一改成新色系的變數"""
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        found = set()
        for f in (ROOT / 'content').rglob('lesson.html'):
            found |= set(re.findall(r'((?:fill|stroke)="#[0-9A-Fa-f]{6}")', f.read_text(encoding='utf-8')))
        for attr in found:
            self.assertIn('figure svg [%s]' % attr, css, attr)

    def test_main_column_centered_on_wide_screens(self):
        """寬螢幕上課文欄要在側欄右邊剩下的空間置中，不要貼左、右邊整片空著"""
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        self.assertIn('.main{margin-left:calc(272px + max(0px, (100vw - 272px - 848px) / 2))', css)

    def test_section_heading_text_can_shrink(self):
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        self.assertIn('h3.head>span{min-width:0}', css)

    def test_theme_switch_fades(self):
        """按開關時顏色要漸變（Tim：不然眼睛不舒服）；只在切換那一下，開頁不漸變；系統要求減少動態效果時不漸變"""
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        rule = re.search(r'\.theme-fade[^{]*\{[^}]*\}', css)
        self.assertIsNotNone(rule)
        for prop in ('background-color', 'color', 'border-color', 'fill', 'stroke'):
            self.assertIn(prop, rule.group(0))
        self.assertRegex(css, r'prefers-reduced-motion:reduce\)\{[^}]*\.theme-fade')
        js = (self.out / 'theme.js').read_text(encoding='utf-8')
        self.assertIn("classList.add('theme-fade')", js)
        self.assertIn("classList.remove('theme-fade')", js)

    def test_theme_toggle_on_every_page(self):
        self.assertTrue((self.out / 'theme.js').exists())
        for page, src in (('index.html', 'theme.js'), ('english/index.html', '../theme.js')):
            html = (self.out / page).read_text(encoding='utf-8')
            head = html[:html.index('</head>')]
            self.assertIn('<script src="%s"></script>' % src, head, page)   # 放在 head，開頁不會先閃一下亮色
            self.assertIn('id="themeBtn"', html, page)
        icons = (ROOT / 'builder' / 'templates' / 'icons.svg').read_text(encoding='utf-8')
        for name in ('ic-moon', 'ic-sun'):
            self.assertIn('<symbol id="%s"' % name, icons)

    def test_hidden_attribute_wins_over_display(self):
        """成績卡、按鈕列這些用 display:flex 的元素，加了 hidden 也要真的消失"""
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        self.assertIn('[hidden]{display:none!important}', css)

    def test_home_resume_and_cards(self):
        html = (self.out / 'index.html').read_text(encoding='utf-8')
        for i in ('id="resume"', 'id="resumeIcon"', 'id="resumeMod"', 'id="resumeLesson"'):
            self.assertIn(i, html, i)
        for mod in self.mods:
            self.assertIn('data-card="%s"' % mod['id'], html)
            self.assertIn('data-bar="%s"' % mod['id'], html)
        self.assertNotIn(self.site['site_intro'], html)   # 長介紹不再放首頁

    def test_fixnote_styles(self):
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        self.assertIn('mark.fixnote', css)
        self.assertIn('attr(data-note)', css)   # 提示文字來自 data-note，純 CSS 不用 JavaScript
        self.assertIn('a.fixsrc', css)


def build_variant(firebase_cfg):
    """複製 content/ 到暫存區，依參數放或拿掉 firebase.json，建置後回傳 dist 路徑。"""
    tmp = Path(tempfile.mkdtemp())
    content = tmp / 'content'
    shutil.copytree(ROOT / 'content', content)
    fb = content / 'firebase.json'
    if firebase_cfg is None:
        if fb.exists():
            fb.unlink()
    else:
        fb.write_text(json.dumps(firebase_cfg), encoding='utf-8')
    out = tmp / 'dist'
    builder.build(content_dir=content, out_dir=out)
    return out


class TestFirebaseInjection(unittest.TestCase):
    CFG = {'apiKey': 'test-key', 'authDomain': 'test.firebaseapp.com', 'projectId': 'test'}

    def test_off_without_config(self):
        out = build_variant(None)
        for page in ('k8s/index.html', 'index.html'):
            html = (out / page).read_text(encoding='utf-8')
            self.assertNotIn('firebasejs', html, page)
            self.assertNotIn('FIREBASE_CONFIG', html, page)
            self.assertNotIn('sync.js', html, page)
        self.assertFalse((out / 'sync.js').exists())

    def test_on_with_config(self):
        out = build_variant(self.CFG)
        for mid in ('k8s', 'database'):
            html = (out / mid / 'index.html').read_text(encoding='utf-8')
            self.assertIn('var FIREBASE_CONFIG=', html, mid)
            self.assertIn('"apiKey": "test-key"', html, mid)
            for part in ('firebase-app-compat.js', 'firebase-auth-compat.js',
                         'firebase-firestore-compat.js'):
                self.assertIn('https://www.gstatic.com/firebasejs/10.14.1/' + part, html, mid)
            self.assertIn('<script src="../sync.js"></script>', html, mid)
            # 順序：course.js 要先於 sync.js（sync.js 依賴 NotesCourse）
            self.assertLess(html.index('course.js'), html.index('sync.js'), mid)
        self.assertTrue((out / 'sync.js').exists())
        # 首頁也要能登入登出：同一段 SDK，sync.js 走同層路徑；且要在首頁自己的 script（開 NotesHome 掛勾）之後
        home = (out / 'index.html').read_text(encoding='utf-8')
        self.assertIn('var FIREBASE_CONFIG=', home)
        self.assertIn('<script src="sync.js"></script>', home)
        self.assertIn('id="syncHint"', home)
        self.assertLess(home.index('window.NotesHome='), home.index('<script src="sync.js">'))

    def test_placeholder_never_leaks(self):
        for out in (build_variant(None), build_variant(self.CFG)):
            for page in out.rglob('*.html'):
                self.assertNotIn('__SYNC__', page.read_text(encoding='utf-8'), str(page))



class TestJapaneseStyle(unittest.TestCase):
    """日文：日文字型只套在 lang="ja"、讀音有樣式、例句清單、模組圖示。"""
    TPL = ROOT / 'builder' / 'templates'

    def test_module_page_loads_jp_font(self):
        self.assertIn('Noto+Sans+JP', (self.TPL / 'module.html').read_text(encoding='utf-8'))

    def test_lang_ja_uses_jp_font(self):
        css = (self.TPL / 'style.css').read_text(encoding='utf-8')
        self.assertRegex(css, r'\[lang\|="ja"\]\{[^}]*"Noto Sans JP"')

    def test_ruby_and_example_list_styled(self):
        css = (self.TPL / 'style.css').read_text(encoding='utf-8')
        self.assertIn('rt{', css)
        self.assertIn('.jx', css)

    def test_japanese_icon(self):
        self.assertIn('id="ic-japanese"', (self.TPL / 'icons.svg').read_text(encoding='utf-8'))


class TestRubyLayout(unittest.TestCase):
    """讀音比漢字寬時漢字不要被撐開（週 末）；課中練習選項的文字要包成一塊，不然 flex 把 <ruby> 和後面的假名拆成兩項、中間多出間距（書　きます）。"""
    TPL = ROOT / 'builder' / 'templates'

    def test_ruby_does_not_spread_base(self):
        css = (self.TPL / 'style.css').read_text(encoding='utf-8')
        self.assertRegex(css, r'ruby\{[^}]*ruby-align:center')

    def test_drill_option_text_wrapped(self):
        js = (self.TPL / 'course.js').read_text(encoding='utf-8')
        start = js.index('function initDrills')
        self.assertIn('class="tx"', js[start:start + 1500])


class TestOptionHeights(unittest.TestCase):
    """同一題的選項有的有讀音、有的沒有時，行高要一致（只看單一選項會一高一低）。"""

    def test_line_height_set_on_whole_option_list(self):
        css = (ROOT / 'builder' / 'templates' / 'style.css').read_text(encoding='utf-8')
        self.assertIn('.opts:has(ruby) .opt .tx', css)
        self.assertIn('.dopts:has(ruby) li .tx', css)
        self.assertNotIn(',.opt .tx,', css)



class TestDeployWorkflow(unittest.TestCase):
    """只有 main 一條分支：推上去就測試、建置、發佈（2026-12-02 併回 ask-ai 之後）。"""
    def setUp(self):
        self.yml = (ROOT / '.github' / 'workflows' / 'deploy.yml').read_text(encoding='utf-8')

    def test_main_triggers(self):
        self.assertIn('branches: [main]', self.yml)

    def test_deploy_not_gated_by_branch_variable(self):
        self.assertNotIn('DEPLOY_BRANCH', self.yml)

    def test_single_concurrency_group(self):
        self.assertIn('group: pages\n', self.yml)
        self.assertIn('cancel-in-progress: false', self.yml)


class TestSceneStyle(unittest.TestCase):
    """課文逐步場景的樣式（規格 2026-12-02-step-scenes-design.md）：該有的狀態都有，顏色只用變數"""
    def test_styles_exist(self):
        css = (ROOT / 'builder' / 'templates' / 'style.css').read_text(encoding='utf-8')
        for sel in ('.scene', '.scene .sc-box.on rect', '.scene .sc-box.done rect', '.scene .sc-box.bad rect',
                    '.scene .sc-link.on', '.scene .sc-pkt.die', '.scene .sc-dot.on', '.scene .sc-txt', '.scene .sc-note'):
            self.assertIn(sel + '{', css, sel)
        block = re.search(r'\.scene\{.*?\n\n', css, re.S).group(0)
        self.assertIn('@media (prefers-reduced-motion:reduce){.scene .sc-link.on{animation:none}}', css)   # 會自己動的東西要能關
        self.assertNotRegex(block, r'#[0-9A-Fa-f]{3,8}\b', '場景樣式不寫死色號')


class TestAskAiStyle(unittest.TestCase):
    def setUp(self):
        self.css = (ROOT / 'builder' / 'templates' / 'style.css').read_text(encoding='utf-8')
        self.svg = (ROOT / 'builder' / 'templates' / 'icons.svg').read_text(encoding='utf-8')
        self.js = (ROOT / 'builder' / 'templates' / 'askai.js').read_text(encoding='utf-8')

    def test_no_background_token_refresh(self):
        # 每問一題本來就拿一張只能用一次的通行證；背景自動更新只會多花 reCAPTCHA 每月 1 萬次的免費驗證
        self.assertNotIn('isTokenAutoRefreshEnabled: true', self.js)

    def test_styles_exist(self):
        for sel in ('.askbtn', '.askai', '.askai .aa-log', '.askai .aa-note'):
            self.assertIn(sel + '{', self.css.replace(' {', '{'))

    def test_mobile_sheet(self):
        self.assertRegex(self.css, r'@media \(max-width:720px\)\{[^@]*\.askai\{')

    def test_icons(self):
        self.assertIn('id="ic-ask"', self.svg)
        self.assertIn('id="ic-close"', self.svg)

    def test_mock_only_on_localhost(self):
        self.assertIn("/^(localhost|127\\.0\\.0\\.1)$/.test(location.hostname)", self.js)

    def test_privacy_note(self):
        self.assertIn('免費版：問題與回答會被 Google 用來改進產品，不要貼個人資料。', self.js)


if __name__ == '__main__':
    unittest.main()
