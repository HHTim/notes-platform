# -*- coding: utf-8 -*-
# 讀 content/ 全部，組出整個平台到 dist/（每次整站重建，不做增量）
import json, re, shutil
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# 不需要關閉標籤的元素（HTML 規格叫 void 元素），配對檢查時跳過
VOID_TAGS = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
             'link', 'meta', 'param', 'source', 'track', 'wbr'}


class TagBalanceChecker(HTMLParser):
    """開閉標籤要一一配對。多一個 </article> 會把該課的測驗、導覽擠到文章外面，瀏覽器不會報錯，
    所以在建置時抓。錯誤存在 self.errors，每筆是一句人看得懂的話。"""

    def __init__(self):
        super().__init__()
        self.stack = []      # 還沒關閉的 (標籤名, 行號)
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID_TAGS:
            self.stack.append((tag, self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        pass   # <path/> 這種自己關閉的寫法，開與閉在同一處，不上堆疊

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        line = self.getpos()[0]
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()
        elif self.stack:
            self.errors.append('第 %d 行的 </%s> 對不上——此時還沒關閉的是第 %d 行的 <%s>'
                               % (line, tag, self.stack[-1][1], self.stack[-1][0]))
        else:
            self.errors.append('第 %d 行的 </%s> 沒有對應的開頭標籤' % (line, tag))

    def close(self):
        super().close()
        for tag, line in self.stack:
            self.errors.append('第 %d 行的 <%s> 沒有關閉' % (line, tag))


def check_tag_balance(html, where):
    """where 是給人看的位置，例如 k8s/07-cluster-brain/lesson.html。不平衡就中止建置。"""
    p = TagBalanceChecker()
    p.feed(html)
    p.close()
    if p.errors:
        raise SystemExit('建置中止：%s 的標籤沒配對\n  ' % where + '\n  '.join(p.errors))


class DrillChecker(HTMLParser):
    """課中練習 <div class="drill">：選項在 <ul class="dopts"> 的 <li>，正解那個帶 data-ok，
    解析是 <p class="dexp">。正解不是剛好一個、沒有解析、選項不是 2〜5 個，就記一筆錯誤。"""

    def __init__(self):
        super().__init__()
        self.errors = []
        self.depth = 0       # 進到 drill 之後的 div 層數；0 表示不在 drill 裡
        self.cur = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get('class') or '').split()
        if tag == 'div' and self.depth == 0 and 'drill' in classes:
            self.depth = 1
            self.cur = {'line': self.getpos()[0], 'opts': 0, 'ok': 0, 'exp': False}
            return
        if self.depth == 0:
            return
        if tag == 'div':
            self.depth += 1
        elif tag == 'li':
            self.cur['opts'] += 1
            if 'data-ok' in a:
                self.cur['ok'] += 1
        elif tag == 'p' and 'dexp' in classes:
            self.cur['exp'] = True

    def handle_endtag(self, tag):
        if self.depth and tag == 'div':
            self.depth -= 1
            if self.depth == 0:
                d = self.cur
                if d['ok'] != 1:
                    self.errors.append('第 %d 行的練習題正解有 %d 個，要剛好 1 個（在那個 <li> 加 data-ok）'
                                       % (d['line'], d['ok']))
                if not d['exp']:
                    self.errors.append('第 %d 行的練習題沒有解析（<p class="dexp">）' % d['line'])
                if not 2 <= d['opts'] <= 5:
                    self.errors.append('第 %d 行的練習題有 %d 個選項，要 2〜5 個' % (d['line'], d['opts']))


SCENE_STATE_NODE_KEYS = ('on', 'done', 'off')
SCENE_STATE_NODE_MAPS = ('status', 'counts', 'data')
SCENE_STATE_LINK_MAPS = ('flow', 'drops')
SCENE_FLOW_VALUES = ('go', 'mixed', 'back')
SCENE_STATUS_VALUES = ('ok', 'bad', 'off')
SCENE_PLACEHOLDER = re.compile(r'<div class="scene" data-scene="([a-z0-9-]+)"></div>')


def scene_errors(scenes, html):
    """課文逐步場景（規格 2026-12-02-step-scenes-design.md）：scenes.json 的每個場景要有 3〜20 步，
    步驟裡提到的格子與線都要存在，講解只能放少量 HTML，課文裡要有同名的佔位元素。回傳錯誤訊息清單。"""
    errs = []
    ids = []
    for sc in scenes:
        sid = sc.get('id', '')
        if not re.fullmatch(r'[a-z0-9-]+', sid or ''):
            errs.append('場景 id 不合法：%r（只能小寫字母、數字、連字號）' % sid)
        if sid in ids:
            errs.append('場景 id 重複：%s' % sid)
        ids.append(sid)
        if not (sc.get('title') or '').strip():
            errs.append('場景 %s 沒有 title' % sid)
        nodes = [n.get('id') for n in sc.get('nodes', [])]
        for n in sc.get('nodes', []):
            if 'row' in n and not (isinstance(n['row'], int) and not isinstance(n['row'], bool) and n['row'] >= 0):
                errs.append('場景 %s 格子 %s 的 row 要是 0 起的整數' % (sid, n.get('id')))
            if 'col' in n and not (isinstance(n['col'], int) and not isinstance(n['col'], bool) and n['col'] >= 0):
                errs.append('場景 %s 格子 %s 的 col 要是 0 起的整數' % (sid, n.get('id')))
        if len(set(nodes)) != len(nodes):
            errs.append('場景 %s 的格子 id 重複' % sid)
        links = set()
        for ln in sc.get('links', []):
            if len(ln) != 2 or ln[0] not in nodes or ln[1] not in nodes:
                errs.append('場景 %s 的線 %r 兩端要是格子 id' % (sid, ln))
            else:
                links.add((ln[0], ln[1])); links.add((ln[1], ln[0]))
        steps = sc.get('steps', [])
        if not 3 <= len(steps) <= 20:
            errs.append('場景 %s 有 %d 步，要 3 到 20 步' % (sid, len(steps)))
        for i, st in enumerate(steps, 1):
            if not (st.get('title') or '').strip() or not (st.get('body') or '').strip():
                errs.append('場景 %s 第 %d 步缺 title 或 body' % (sid, i))
            note = st.get('note') or {}
            for what, text in (('body', st.get('body') or ''), ('note', note.get('text') or '')):
                if '<script' in text.lower() or 'style=' in text.lower():
                    errs.append('場景 %s 第 %d 步的 %s 不准含 script 或行內樣式' % (sid, i, what))
                chk = TagBalanceChecker(); chk.feed(text); chk.close()
                errs += ['場景 %s 第 %d 步的 %s：%s' % (sid, i, what, e) for e in chk.errors]
            state = st.get('state') or {}
            for key in SCENE_STATE_NODE_KEYS:
                for n in state.get(key, []):
                    if n not in nodes:
                        errs.append('場景 %s 第 %d 步的 %s 提到不存在的格子：%s' % (sid, i, key, n))
            for key in SCENE_STATE_NODE_MAPS:
                for n in (state.get(key) or {}):
                    if n not in nodes:
                        errs.append('場景 %s 第 %d 步的 %s 提到不存在的格子：%s' % (sid, i, key, n))
            for key in SCENE_STATE_LINK_MAPS:
                for k, v in (state.get(key) or {}).items():
                    pair = tuple(k.split('>'))
                    if len(pair) != 2 or pair not in links:
                        errs.append('場景 %s 第 %d 步的 %s 提到不存在的線：%s' % (sid, i, key, k))
                    if key == 'flow' and v not in SCENE_FLOW_VALUES:
                        errs.append('場景 %s 第 %d 步的 flow 值 %r 不認得（只能 go、mixed、back）' % (sid, i, v))
            for n, v in (state.get('status') or {}).items():
                if v not in SCENE_STATUS_VALUES:
                    errs.append('場景 %s 第 %d 步的 status 值 %r 不認得（只能 ok、bad、off）' % (sid, i, v))
    placeholders = SCENE_PLACEHOLDER.findall(html)
    for sid in ids:
        n = placeholders.count(sid)
        if n != 1:
            errs.append('缺佔位元素或重複：<div class="scene" data-scene="%s"></div> 出現 %d 次' % (sid, n))
    for ph in placeholders:
        if ph not in ids:
            errs.append('佔位元素沒有資料：%s' % ph)
    return errs


def drill_errors(html):
    p = DrillChecker()
    p.feed(html)
    p.close()
    return p.errors


KANA_RE = re.compile(r'[\u3041-\u3096\u309D-\u309F\u30A1-\u30FA\u30FC-\u30FF]')   # 不含「・」（中文也用）
KANJI_RE = re.compile(r'[\u3400-\u4DBF\u4E00-\u9FFF\u3005]')                       # 含「々」


class JaChecker(HTMLParser):
    """日文模組的兩條規則：假名一定在 lang="ja" 底下（不然日文漢字會用中文字形）；
    lang="ja" 底下的漢字一定在 <ruby> 裡（不然漏標讀音）。<rt>、<rp> 裡的字不檢查。"""

    def __init__(self, need_ruby=True):
        super().__init__()
        self.need_ruby = need_ruby
        self.errors = []     # (行號, 說明)
        self.stack = []      # 每層 (tag, 是日文, 在 ruby 裡, 在 rt 裡)

    def _top(self):
        return self.stack[-1][1:] if self.stack else (False, False, False)

    def handle_starttag(self, tag, attrs):
        if tag in VOID_TAGS:
            return
        ja, ruby, rt = self._top()
        a = dict(attrs)
        if 'lang' in a:
            ja = (a['lang'] or '').lower().startswith('ja')
        self.stack.append((tag, ja, ruby or tag == 'ruby', rt or tag in ('rt', 'rp')))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        ja, ruby, rt = self._top()
        if rt:
            return
        line = self.getpos()[0]
        if not ja:
            m = KANA_RE.search(data)
            if m:
                self.errors.append((line + data.count('\n', 0, m.start()),
                                    '的「%s」有日文假名，要放在 lang="ja" 的元素裡' % data.strip()[:20]))
        elif not ruby and self.need_ruby:
            m = KANJI_RE.search(data)
            if m:
                self.errors.append((line + data.count('\n', 0, m.start()),
                                    '的漢字「%s」沒標讀音（要包在 <ruby> 裡）' % m.group()))


def _ja_check(html, need_ruby=True):
    p = JaChecker(need_ruby)
    p.feed(html)
    p.close()
    return p.errors


def ja_errors(html):
    return ['第 %d 行%s' % (line, msg) for line, msg in _ja_check(html)]


def ja_desc_errors(desc):
    """課的一行摘要（desc）：日文要包 lang="ja"（字型），不要求標讀音"""
    return [msg.lstrip('的') for _, msg in _ja_check(desc, need_ruby=False)]


def ja_quiz_errors(questions):
    errs = []
    for i, q in enumerate(questions, 1):
        fields = [('題目', q.get('q', ''))] + [('選項 %d' % j, o) for j, o in enumerate(q.get('opts', []), 1)] \
            + [('解析', q.get('exp', ''))]
        for name, text in fields:
            errs += ['第 %d 題（%s）%s' % (i, name, msg) for _, msg in _ja_check(text)]
    return errs


def load_templates(tpl_dir):
    names = ('style.css', 'course.js', 'sync.js', 'theme.js', 'module.html', 'home.html', 'favicon.svg', 'icons.svg', 'askai.js', 'scene.js')
    return {n: (tpl_dir / n).read_text(encoding='utf-8') for n in names if (tpl_dir / n).exists()}


SLUG_RE = re.compile(r'^[a-z0-9-]+$')   # 要跟 course.js 的路由 /^#\/lesson\/([a-z0-9-]+)$/ 一致
ICON_ID_RE = re.compile(r'<symbol id="ic-([a-z0-9-]+)"')


def icon_names(icons_svg):
    """icons.svg 裡所有 <symbol id="ic-名稱"> 的名稱集合"""
    return set(ICON_ID_RE.findall(icons_svg))


def check_icons(mods, names):
    """modules.json 的 icon 要是 icons.svg 裡有的名稱；對不到就中止建置並說是哪個模組"""
    bad = ['%s 沒有填 icon' % m['id'] if not m['icon'] else '%s 的 icon「%s」' % (m['id'], m['icon'])
           for m in mods if not m['icon'] or m['icon'] not in names]
    if bad:
        raise SystemExit('建置中止：modules.json 的圖示名稱對不到 builder/templates/icons.svg\n  ' + '\n  '.join(bad))


def icon_html(name, cls='ic'):
    return '<svg class="%s" aria-hidden="true"><use href="#ic-%s"/></svg>' % (cls, name)


HEAD_RE = re.compile(r'<h3 class="head">(.*?)</h3>', re.S)


def title_html(t):
    """標題在全形冒號後面標一個換行點（<wbr>）；樣式讓標題其他地方盡量不斷（word-break:keep-all），
    所以要換行時會斷在冒號後面，不會斷在詞中間。標題裡有標籤（例如 <code>）就不動。"""
    if '：' not in t or '<' in t:
        return t
    return t.replace('：', '：<wbr>')
TAG_RE = re.compile(r'<[^>]+>')
RT_RE = re.compile(r'<(rt|rp)\b[^>]*>.*?</\1>', re.S)   # 讀音（振假名）不進目錄的文字
JA_SPAN_RE = re.compile(r'<span lang="ja">(.*?)</span>', re.S)


def heading_text(h):
    """小節標題給側欄與目錄用的文字：拿掉讀音與其他標籤，只留 <span lang="ja">（日文才會用日文字型）"""
    h = RT_RE.sub('', h)
    h = JA_SPAN_RE.sub(lambda m: '\x00%s\x01' % TAG_RE.sub('', m.group(1)), h)
    h = TAG_RE.sub('', h).replace('\x00', '<span lang="ja">').replace('\x01', '</span>')
    return re.sub(r'\s+', ' ', h).strip()


def section_titles(html, slug):
    """把每個 <h3 class="head"> 補上 id="<slug>-sec-N"，回傳 (新 html, [標題純文字])。
    所有課的標題都寫成 <h3 class="head">，沒有別的屬性。"""
    titles = []

    def rep(m):
        titles.append(heading_text(m.group(1)))
        # h3.head 是 flex（前面有小方塊）：文字包成一塊，<wbr> 才不會把字拆成兩個項目、中間多出間距；
        # 這一塊配 min-width:0，長標題在手機上才縮得下
        inner = '<span>%s</span>' % title_html(m.group(1))
        return '<h3 class="head" id="%s-sec-%d">%s</h3>' % (slug, len(titles), inner)
    return HEAD_RE.sub(rep, html), titles


def toc_entries(L):
    """本課小節：(目標 id, 顯示文字)。小節、課中練習（有才列）、隨堂測驗。"""
    items = [('%s-sec-%d' % (L['slug'], i + 1), t) for i, t in enumerate(L['sections'])]
    if L['has_drill']:
        items.append(('%s-drill' % L['slug'], '課中練習'))
    items.append(('%s-quiz' % L['slug'], '隨堂測驗'))
    return items


def toc_html(L):
    """課首的目錄（手機用；電腦寬度 CSS 會藏起來改看側欄的小節）。
    連結不用 #id（會被路由當成換頁），用 data-goto 交給 course.js 捲動。"""
    lis = ''.join('<li><a href="#" data-goto="%s">%s</a></li>' % (i, t) for i, t in toc_entries(L))
    return '<details class="toc" open><summary>本課小節</summary><ol>%s</ol></details>\n' % lis


def subs_html(L):
    """側欄裡該課底下的小節（電腦用；只有目前這課會被 course.js 打開）"""
    links = ''.join('<a href="#" data-goto="%s">%s</a>' % (i, t) for i, t in toc_entries(L))
    return '  <div class="subs" data-subs="%s" hidden>%s</div>\n' % (L['slug'], links)


def wrong_html():
    """錯題區的頁殼；內容由 course.js 依本機紀錄畫出來"""
    return ('<article id="pg-wrong" hidden>\n'
            '<p class="crumb"><a href="#/">課綱總覽</a> › 錯題區</p>\n'
            '<h1 class="lt">錯題區 <span class="cnt" id="wrongCount" hidden></span></h1>\n'
            '<div id="wrongBody"></div>\n'
            '</article>\n')


DQ_RE = re.compile(r'<p class="dq">(.*?)</p>', re.S)
BLANK_RE = re.compile(r'_{3,}|-{3,}')   # 跟 course.js 的 NotesQuiz.isBlank 同一條規則


def mix_slugs(mod):
    """混合練習收題的課：module.json 的 mix.groups 列到的分組"""
    groups = set((mod.get('mix') or {}).get('groups') or [])
    return [L['slug'] for L in mod['lessons'] if L.get('group') in groups]


def mix_errors(mod):
    """混合練習設定（規格 2026-12-07-mixed-practice-design.md）：size、minutes 是正整數，
    groups 每個分組都要存在，收題的課裡可抽的挖空題至少 size 題。沒有 mix 就不檢查。"""
    mix = mod.get('mix')
    if mix is None:
        return []
    errs = []
    for k in ('size', 'minutes'):
        v = mix.get(k)
        if not (isinstance(v, int) and not isinstance(v, bool) and v > 0):
            errs.append('mix.%s 要是正整數，現在是 %r' % (k, v))
    groups = mix.get('groups')
    if not isinstance(groups, list) or not groups:
        errs.append('mix.groups 要列出至少一個分組')
        groups = []
    have = {L.get('group') for L in mod['lessons']}
    for g in groups:
        if g not in have:
            errs.append('mix.groups 的分組「%s」不存在' % g)
    slugs = set(mix_slugs(mod))
    n = sum(1 for L in mod['lessons'] if L['slug'] in slugs
            for q in DQ_RE.findall(L['html']) if BLANK_RE.search(q))
    if isinstance(mix.get('size'), int) and n < mix['size']:
        errs.append('可抽的挖空題只有 %d 題，比 mix.size 的 %d 題少' % (n, mix['size']))
    return errs


def mix_html():
    """混合練習的頁殼；開始畫面與題目由 course.js 畫"""
    return ('<article id="pg-mix" hidden>\n'
            '<p class="crumb"><a href="#/">課綱總覽</a> › 混合練習</p>\n'
            '<h1 class="lt">混合練習</h1>\n'
            '<div id="mixBody"></div>\n'
            '</article>\n')


def check_slugs(mods):
    """slug 全站唯一、只含小寫英數與連字號。撞名會讓頁面裡的 QUIZ 字典後者蓋前者；
    不合法的 slug 路由不認，那一課永遠開不到。不合就中止建置並說是哪幾課。"""
    seen = {}
    errors = []
    for mod in mods:
        for L in mod['lessons']:
            where = '%s/%s' % (mod['id'], L['dir'])
            slug = L['slug']
            if not SLUG_RE.match(slug):
                errors.append('%s 的 slug「%s」不合法：只能用小寫英文字母、數字、連字號' % (where, slug))
            if slug in seen:
                errors.append('%s 與 %s 的 slug 撞名，都叫「%s」' % (seen[slug], where, slug))
            else:
                seen[slug] = where
    if errors:
        raise SystemExit('建置中止：課程 slug 有問題\n  ' + '\n  '.join(errors))


def load_site(content_dir):
    site = json.loads((content_dir / 'modules.json').read_text(encoding='utf-8'))
    mods = []
    for entry in site['modules']:
        mdir = content_dir / entry['id']
        mod = json.loads((mdir / 'module.json').read_text(encoding='utf-8'))
        mod['id'], mod['icon'] = entry['id'], entry.get('icon')
        for L in mod['lessons']:
            ldir = mdir / L['dir']
            L['html'] = (ldir / 'lesson.html').read_text(encoding='utf-8')
            check_tag_balance(L['html'], '%s/%s/lesson.html' % (entry['id'], L['dir']))
            errs = drill_errors(L['html'])
            if errs:
                raise SystemExit('建置中止：%s/%s/lesson.html 的課中練習有問題\n  ' % (entry['id'], L['dir'])
                                 + '\n  '.join(errs))
            L['quiz'] = json.loads((ldir / 'quiz.json').read_text(encoding='utf-8'))['questions']
            sc = ldir / 'scenes.json'   # 課文逐步場景（規格 2026-12-02-step-scenes-design.md）；沒有這個檔就沒有場景
            L['scenes'] = json.loads(sc.read_text(encoding='utf-8'))['scenes'] if sc.exists() else []
            errs = scene_errors(L['scenes'], L['html'])
            if errs:
                raise SystemExit('建置中止：%s/%s 的場景有問題\n  ' % (entry['id'], L['dir']) + '\n  '.join(errs))
            if mod.get('lang') == 'ja':
                errs = ja_errors(L['html']) + ja_quiz_errors(L['quiz']) \
                    + ['module.json 這課的 desc：%s' % e for e in ja_desc_errors(L.get('desc', ''))]
                if errs:
                    raise SystemExit('建置中止：%s/%s 的日文沒標好\n  ' % (entry['id'], L['dir'])
                                     + '\n  '.join(errs))
            L['html'], L['sections'] = section_titles(L['html'], L['slug'])
            L['has_drill'] = '<div class="drill"' in L['html']
            if L['has_drill']:
                L['html'] = L['html'].replace('<div class="drill"', '<div class="drill" id="%s-drill"' % L['slug'], 1)
            L['assets'] = ldir / 'assets'
        errs = mix_errors(mod)
        if errs:
            raise SystemExit('建置中止：%s 的 mix 設定有問題\n  ' % entry['id'] + '\n  '.join(errs))
        mods.append(mod)
    check_slugs(mods)
    fb = content_dir / 'firebase.json'
    site['firebase'] = json.loads(fb.read_text(encoding='utf-8')) if fb.exists() else None
    ak = content_dir / 'askai.json'   # 選字問 AI 的設定（規格 2026-10-14-ask-ai-design.md）；沒有這個檔就整站不放
    site['askai'] = json.loads(ak.read_text(encoding='utf-8')) if ak.exists() else None
    return site, mods


def sidebar_html(mod):
    out = ['  <a href="#/" data-nav="ov" class="ov">%s<span>課綱總覽</span></a>\n' % icon_html('book'),
           '  <a href="#/wrong" data-nav="wrong" class="wrong">%s<span>錯題區</span>'
           '<span class="cnt" data-wrongcnt hidden></span></a>\n' % icon_html('flag')]
    if mod.get('mix'):
        out.append('  <a href="#/mix" data-nav="mix" class="mix">%s<span>混合練習</span></a>\n' % icon_html('mix'))
    group = None
    for i, L in enumerate(mod['lessons']):
        if L.get('group') and L['group'] != group:
            group = L['group']
            out.append('  <div class="group">%s</div>\n' % group)
        out.append('  <a href="#/lesson/%s" data-nav="%s"><span class="n">%d.</span>'
                   '<span>%s</span><span class="st" data-st="%s"></span></a>\n'
                   % (L['slug'], L['slug'], i + 1, L['title'], L['slug']))
        out.append(subs_html(L))
    return ''.join(out)


def intro_html(intro):
    """總覽開場：一個字串是一段；陣列裡的字串各成一段，巢狀陣列變成列點。"""
    if isinstance(intro, str):
        intro = [intro]
    out = []
    for block in intro:
        if isinstance(block, list):
            out.append('<ul class="ov-points">\n%s</ul>\n' % ''.join('<li>%s</li>\n' % x for x in block))
        else:
            out.append('<p>%s</p>\n' % block)
    return ''.join(out)


def overview_html(mod):
    o = ['<article id="pg-ov">\n<div class="ov-hero">\n<p class="kick">%s</p>\n<h1>%s</h1>\n'
         % (mod['kick'], mod['title'])]
    o.append(intro_html(mod['overview_intro']))
    o.append('<p class="ov-progress" id="ovProgress"></p>\n</div>\n<div class="lesson-list">\n')
    tick = icon_html('check', 'ic ok')
    for i, L in enumerate(mod['lessons']):
        o.append('<a href="#/lesson/%s"><span class="n">%d</span><span class="tt"><b>%s</b>'
                 '<span>%s</span></span><span class="done" data-ovtick="%s" hidden>%s</span>'
                 '<span class="mins">%d 分</span></a>\n'
                 % (L['slug'], i + 1, L['title'], L['desc'], L['slug'], tick, L['mins']))
    o.append('</div>\n<footer class="site">%s</footer>\n</article>\n' % mod['footer_note'])
    return ''.join(o)


def article_html(mod, i, L):
    N = len(mod['lessons'])
    a = ['<article id="pg-%s" hidden>\n' % L['slug']]
    a.append('<p class="crumb"><a href="#/">課綱總覽</a> › 第 %d 課 / 共 %d 課</p>\n' % (i + 1, N))
    a.append('<h1 class="lt">%s</h1>\n' % title_html(L['title']))
    a.append('<div class="meta"><span class="chip g">第 %d 課 / 共 %d 課</span>'
             '<span class="chip">約 %d 分鐘</span></div>\n' % (i + 1, N, L['mins']))
    a.append('<p class="sub">%s</p>\n' % L['desc'])
    a.append(toc_html(L))
    a.append(L['html'] + '\n')   # 「讀完這課你會」框、內文、「重點整理」框都在 lesson.html 裡
    a.append('<div class="quiz" id="%s-quiz" data-quiz="%s"></div>\n' % (L['slug'], L['slug']))
    a.append('<nav class="pager">')
    if i > 0:
        P = mod['lessons'][i - 1]
        a.append('<a href="#/lesson/%s"><span class="dir">← 上一課</span><span class="t">%s</span></a>'
                 % (P['slug'], P['title']))
    if i < N - 1:
        Nx = mod['lessons'][i + 1]
        a.append('<a class="next" href="#/lesson/%s"><span class="dir">下一課 →</span>'
                 '<span class="t">%s</span></a>' % (Nx['slug'], Nx['title']))
    else:
        a.append('<a class="next" href="#/"><span class="dir">回到</span><span class="t">課綱總覽</span></a>')
    a.append('</nav>\n</article>\n')
    return ''.join(a)


def modsel_html(mods, current_id):
    return ''.join('<option value="%s"%s>%s</option>'
                   % (m['id'], ' selected' if m['id'] == current_id else '', m['title'])
                   for m in mods)


def sync_html(firebase, prefix):
    """登入同步那一段 <script>：Firebase 設定＋SDK＋sync.js。首頁與模組頁都用，差在 sync.js 的相對路徑。
    沒有 content/firebase.json 就整段不放（規格：同步是可選功能）。"""
    if not firebase:
        return ''
    sdk = 'https://www.gstatic.com/firebasejs/10.14.1/firebase-%s-compat.js'
    return ('<script>var FIREBASE_CONFIG=%s;</script>\n' % json.dumps(firebase).replace('</', '<\\/')
            + ''.join('<script src="%s"></script>\n' % (sdk % part) for part in ('app', 'auth', 'firestore'))
            + '<script src="%ssync.js"></script>' % prefix)


ASKAI_SDK = 'https://www.gstatic.com/firebasejs/13.0.0/'


def askai_html(mod, firebase, askai):
    """問 AI 那一段 <script>。要同時有登入（firebase.json）、AI 設定（askai.json）、模組開了 ask_ai 才放。"""
    if not (firebase and askai and mod.get('ask_ai')):
        return ''
    cfg = dict(askai, lang=mod.get('lang', ''), sdk=ASKAI_SDK)
    return ('\n<script>var ASKAI_CONFIG=%s;</script>\n<script src="../askai.js"></script>'
            % json.dumps(cfg, ensure_ascii=False).replace('</', '<\\/'))


def render_module_page(mod, mods, tpl, firebase=None, askai=None):
    quiz = {L['slug']: L['quiz'] for L in mod['lessons']}
    slugs = [L['slug'] for L in mod['lessons']]
    titles = {L['slug']: L['title'] for L in mod['lessons']}
    scenes = {L['slug']: L['scenes'] for L in mod['lessons'] if L.get('scenes')}
    mix = mod.get('mix')
    mix = dict(size=mix['size'], minutes=mix['minutes'], slugs=mix_slugs(mod)) if mix else None
    data = ('var MODULE=%s;\nvar QUIZ=%s;\nvar SLUGS=%s;\nvar TITLES=%s;\nvar SCENES=%s;\nvar MIX=%s;'
            % (json.dumps(mod['id']), json.dumps(quiz, ensure_ascii=False),
               json.dumps(slugs, ensure_ascii=False), json.dumps(titles, ensure_ascii=False),
               json.dumps(scenes, ensure_ascii=False), json.dumps(mix, ensure_ascii=False)))
    data = data.replace('</', '<\\/')   # 防護：測驗文字若含 </ 之類的字，不會提前把嵌入的 <script> 截斷
    sync = sync_html(firebase, '../') + askai_html(mod, firebase, askai)
    arts = [overview_html(mod), wrong_html()] + ([mix_html()] if mod.get('mix') else []) + [article_html(mod, i, L) for i, L in enumerate(mod['lessons'])]
    page = tpl['module.html']
    for key, val in (('__TITLE__', mod['title']), ('__MODSEL__', modsel_html(mods, mod['id'])),
                     ('__SIDEBAR__', sidebar_html(mod)), ('__ARTICLES__', ''.join(arts)),
                     ('__DATA__', data), ('__SYNC__', sync), ('__ICONS__', tpl['icons.svg'])):
        page = page.replace(key, val)
    return page


def render_home_page(site, mods, tpl, firebase=None):
    side = ''.join('  <a href="%s/">%s<span>%s</span></a>\n'
                   % (m['id'], icon_html(m['icon']), m['title']) for m in mods)
    cards = ''.join(
        '<a class="mod-card" href="%s/" data-card="%s">%s<b>%s</b>'
        '<span class="bar"><i data-bar="%s"></i></span>'
        '<span class="stats" data-stat="%s">共 %d 課</span></a>\n'
        % (m['id'], m['id'], icon_html(m['icon'], 'ic big'), m['title'], m['id'], m['id'], len(m['lessons']))
        for m in mods)
    mods_js = json.dumps([{'id': m['id'], 'title': m['title'], 'icon': m['icon'], 'count': len(m['lessons']),
                           'lessons': {L['slug']: L['title'] for L in m['lessons']}} for m in mods],
                         ensure_ascii=False).replace('</', '<\\/')
    page = tpl['home.html']
    for key, val in (('__SITE_TITLE__', site['site_title']), ('__SITE_INTRO__', site['site_intro']),
                     ('__SIDEBAR__', side), ('__CARDS__', cards), ('__MODS__', mods_js),
                     ('__SYNC__', sync_html(firebase, '')), ('__ICONS__', tpl['icons.svg'])):
        page = page.replace(key, val)
    return page


def build(content_dir=None, tpl_dir=None, out_dir=None):
    content_dir = content_dir or ROOT / 'content'
    tpl_dir = tpl_dir or ROOT / 'builder' / 'templates'
    out_dir = out_dir or ROOT / 'dist'
    site, mods = load_site(content_dir)
    tpl = load_templates(tpl_dir)
    check_icons(mods, icon_names(tpl['icons.svg']))
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    (out_dir / 'style.css').write_text(tpl['style.css'], encoding='utf-8')
    (out_dir / 'course.js').write_text(tpl['course.js'], encoding='utf-8')
    (out_dir / 'theme.js').write_text(tpl['theme.js'], encoding='utf-8')   # 亮色／暗色切換，每頁的 <head> 都載入
    (out_dir / 'scene.js').write_text(tpl['scene.js'], encoding='utf-8')   # 課文逐步場景（規格 2026-12-02-step-scenes-design.md）
    (out_dir / 'favicon.svg').write_text(tpl['favicon.svg'], encoding='utf-8')   # 網站圖示：分頁、書籤、手機主畫面都用它
    if site['firebase']:
        (out_dir / 'sync.js').write_text(tpl['sync.js'], encoding='utf-8')
    if site['firebase'] and site['askai']:
        (out_dir / 'askai.js').write_text(tpl['askai.js'], encoding='utf-8')
    (out_dir / 'index.html').write_text(render_home_page(site, mods, tpl, site['firebase']), encoding='utf-8')
    for mod in mods:
        d = out_dir / mod['id']
        d.mkdir()
        (d / 'index.html').write_text(render_module_page(mod, mods, tpl, site['firebase'], site['askai']),
                                      encoding='utf-8')
        for L in mod['lessons']:
            if L['assets'].is_dir():   # 規格：每課的圖放自己的 assets/；建置時搬到 assets/<課資料夾>/
                shutil.copytree(L['assets'], d / 'assets' / L['dir'])
    print('built →', out_dir)


if __name__ == '__main__':
    build()
