"""Hand-authored routes for Dolina Zeleného plesa -> routes_src.json
Route geometry:
  F(x, z)   point on the MKŠ north face: x (east), elevation z; snapped onto the lidar
            surface along the face normal (north), near a guessed y.
  plain [x, y] plan points (local metres) for small walls.
Sources: see research file (tatry.nfo.sk, drytooling.pl, miropeto.sk, pl.wikipedia)."""
import json, math, sys
import numpy as np
from scipy import ndimage

SP = '/private/tmp/claude-501/s/421066685196/scratchpad'
D = ndimage.gaussian_filter(np.load(f'{SP}/dem/dem1m.npy'), 1.2)
H = 5500

def h(x, y):
    x = min(max(x, 0), 5798.999); y = min(max(y, 1.001), 5500)
    r, c = H - y, x
    r0, c0 = int(r), int(c); fr, fc = r - r0, c - c0
    return float((D[r0, c0] * (1 - fc) + D[r0, c0 + 1] * fc) * (1 - fr) + (D[r0 + 1, c0] * (1 - fc) + D[r0 + 1, c0 + 1] * fc) * fr)

def yguess(z):  # MKŠ N face: rough plan y for an elevation
    if z <= 2150: return 3000 - (z - 1735) * 225 / 415
    return 2775 - (z - 2150) * 223 / 363

def F(x, z, yg=None, az=0):
    """snap: point with elevation z on the line through (x, yg) along the face normal"""
    a = math.radians(az); nx, ny = math.sin(a), math.cos(a)
    y0 = yguess(z) if yg is None else yg
    best = None
    prev = None
    for i in range(-1000, 1001):
        s = i * 0.5
        px, py = x + nx * s, y0 + ny * s
        v = h(px, py) - z
        if prev is not None and (v > 0) != (prev[0] > 0):
            if best is None or abs(s) < abs(best[0]): best = (s, px, py)
        prev = (v, s)
    if best is None: raise SystemExit(f'no crossing at x={x} z={z}')
    return [round(best[1], 1), round(best[2], 1)]

def crest(pts, half=18, step=6):
    """densify a ridge polyline and push each point to the local high across it"""
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / step)); dx, dy = (x1 - x0) / L, (y1 - y0) / L
        for i in range(n):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            cand = [(x - dy * o, y + dx * o) for o in range(-half, half + 1, 2)]
            bx, by = max(cand, key=lambda p: h(*p)); out.append([round(bx, 1), round(by, 1)])
    out.append(list(pts[-1])); return out

def foot(x, y, az, max_slope=40):
    """walk from a wall point outward (direction az) until the ground flattens"""
    a = math.radians(az); nx, ny = math.sin(a), math.cos(a)
    for i in range(0, 400):
        px, py = x + nx * i, y + ny * i
        g = math.hypot(h(px + 1, py) - h(px - 1, py), h(px, py + 1) - h(px, py - 1)) / 2
        if math.degrees(math.atan(g)) < max_slope and i > 3: return [round(px, 1), round(py, 1)]
    return [x, y]

SUMMIT_MKS = [3010, 2552]
# Nemecký rebrík (OSM 'Statré lávky', lidar traced) from Kotol 1986 to Ušaté sedlo
NR = [[3168, 2850], [3064, 2810], [2941, 2770], [2912, 2754], [2860, 2728], [2797, 2700]]
NW_RIDGE_UP = crest([[2798, 2695], [2900, 2620], [3010, 2552]])
NW_RIDGE = crest([[2635, 3112], [2672, 3050], [2680, 3000], [2700, 2960], [2725, 2900], [2722, 2850], [2702, 2800], [2714, 2752], [2761, 2725], [2798, 2695]]) + NW_RIDGE_UP[1:]
U = 'https://tatry.nfo.sk/tlacsteny.php?kod=10720356:Kežmarský-štít-Malý-Centrum:2513'
UU = 'https://tatry.nfo.sk/tlacsteny.php?kod=09420325:Ušatá-veža:2265'
DT = 'https://drytooling.pl/baza/topo/tatry/'
MKS = 'Malý Kežmarský – ściana N'
JV = 'Jastrabia veža'
KO = 'Kolový štít'
CI = 'Čierny štít'
FL = 'Próg Fľaše'

R = []
def route(**k): R.append(k)

route(id='weberovka', name='Weberovka', pl='Droga Stanisławskiego (Weberówka)', wall=MKS, season=['summer', 'winter'],
      grade='VI', wgrade='M6', len='ok. 900 m', fa='1932 (dolna i górna część), całość 1946; zimą 1953 (Cerman, Puškáš)', approach='ap-center',
      desc='Klasyk ściany: kominem Stanisławskiego (prawe ramię wielkiego „Y”) do Srebrnego Kotła, krótkim kominem w lewo na Niemiecką Drabinę, potem górną ścianą na szczyt. Dolna część ma 10 stanowisk spitowych z łańcuchem.',
      startDesc='Mały piarżysty kocioł pod kominem rozdzielającym Pavúkovą i Bocekovą vežę (Kotol Weberovky / Srebrny Ogródek), u podstawy „Y”. Wejście do kotła trudnym wyciągiem III+, zimą krótki zalodzony próg i ok. 20 m śniegu.',
      descent='Granią na Huncovské sedlo i do Huncovskej kotliny, czerwonym szlakiem do schroniska (ok. 1,5 h, I) albo po Niemieckiej Drabinie (II, lawiniasto zimą).',
      src=[U, DT + '6257-stanislawski-maly-kiezmarski-szczyt'],
      line=[F(2968, 1736), F(2962, 1790), F(2950, 1880), F(2938, 1970), F(2932, 2040), F(2946, 2090), F(2958, 2135), F(2975, 2160),
            F(2990, 2230), F(2994, 2300), F(2975, 2370), F(2985, 2440), SUMMIT_MKS])
route(id='direttissima', name='Direttissima', pl='Direttissima Małego Kieżmarskiego', wall=MKS, season=['summer'],
      grade='VI A2 / RP 6+–7-', len='ok. 500 m do N.R., z górą ok. 900 m', fa='1963; zimą 1964', approach='ap-center',
      desc='Prosta linia dolnego piętra między „Y” a Bocekovą vežą, 11 stanowisk do Niemieckiej Drabiny. Dalej zwykle górną częścią Weberówki.',
      startDesc='Pierwsze stanowisko wspólne z Weberówką, w kotle u podstawy „Y”.', descent='Jak z Weberówki.',
      src=[U, DT + '7374-direttissima-maly-kiezmarski-szczyt'],
      line=[F(2968, 1736), F(2966, 1800), F(2958, 1900), F(2952, 2000), F(2948, 2080), F(2944, 2150)])
route(id='lavy-y', name='Ľavý Y', pl='Lewe ramię Y', wall=MKS, season=['summer', 'winter'],
      grade='V', len='ok. 4 h do N.R.', fa='1950; zimą 1965', approach='ap-center',
      desc='Lewym żlebem-kominem wielkiego „Y” na Niemiecką Drabinę. Stanowiska na spitach (2014); główna linia zjazdów dla zimowych dróg na Kežmarskiej bule.',
      startDesc='W „Y”, przed lewym rozgałęzieniem, nad kotłem Weberówki.', descent='Zjazdy tą samą linią albo Niemiecką Drabiną.',
      src=[U],
      line=[F(2970, 1740), F(2984, 1820), F(3008, 1900), F(3035, 1980), F(3058, 2040), F(3075, 2085)])
route(id='bocek', name='Bocekova cesta', pl='Droga Bocka', wall=MKS, season=['summer'],
      grade='VI A0 (górna V)', len='ok. 900 m', fa='1949; zimą 1956', approach='ap-center',
      desc='Trawiastą półką widoczną od stawu w prawo do rynny, przez okapy, komin i trawiaste pasy do „Bocekovego mužíka”, rynnami pod Bocekovą vežę i w lewo na N.R. Górą rysą z zaklinowanym blokiem (Szczepański) i grzbietem SZ na szczyt.',
      startDesc='Trawiasty trójkąt ok. 30 m na prawo od podstawy „Y”.', descent='Jak z Weberówki.',
      src=[U],
      line=[F(2938, 1740), F(2922, 1800), F(2908, 1880), F(2895, 1980), F(2884, 2080), F(2880, 2150), F(2895, 2185),
            F(2885, 2260), F(2900, 2340)] + NW_RIDGE_UP[NW_RIDGE_UP.index(min(NW_RIDGE_UP, key=lambda p: (p[0] - 2925) ** 2 + (p[1] - 2610) ** 2)):])
route(id='szczepanski', name='Szczepanského cesta', pl='Droga Szczepańskich', wall=MKS, season=['summer', 'winter'],
      grade='IV (górna II–III)', len='ok. 900 m', fa='dolna 1929, górna 1927; zimą 1933, pierwsze zimowe przejście ściany', approach='ap-center',
      desc='Skośną rampą z prawa na lewo przez Wodospad do Kotła 1986, Niemiecką Drabiną w prawo do Złotej Płaśni, kominem z zaklinowanym blokiem na wielki taras i w prawo na grzbiet SZ 60 m pod szczytem. Zimą standardowe obejście górnych płyt.',
      startDesc='Pod kotłem Weberówki, rampa skośnie w lewo przez Wodospad (latem mokro, przy wysokiej wodzie niemożliwe).',
      descent='Granią na Huncovské sedlo i do Huncovskej kotliny.',
      src=[U, DT + '7241-droga-szczepanskich-maly-kiezmarski'],
      line=[F(2990, 1738), F(3040, 1800), F(3090, 1860), F(3135, 1930), F(3165, 1983)] + NR[1:5] + [F(2860, 2300, 2700), F(2880, 2380, 2650), F(2930, 2430, 2620)]
           + NW_RIDGE_UP[NW_RIDGE_UP.index(min(NW_RIDGE_UP, key=lambda p: (p[0] - 2950) ** 2 + (p[1] - 2595) ** 2)):])
route(id='komarnicki', name='Komarnického cesta', pl='Droga Komarnickiego', wall=MKS, season=['summer'],
      grade='V', len='ok. 4 h z N.R.', fa='1912, pierwsza droga na ścianie N; zimą 1953', approach='ap-center',
      desc='Lewą częścią górnej ściany: żebra i pasy, 40 m biała ścianka, wielki odłamany blok, gładkie płyty i pary zębów skalnych; łączy się z Weberówką pod szczytem.',
      startDesc='Na Niemieckiej Drabinie, u rysy biegnącej z prawa na lewo nad charakterystyczną przewieszoną płytą; naprzeciw igła skalna na zewnątrz „kulisy”.',
      descent='Jak z Weberówki.', src=[U],
      line=[F(3005, 2125), F(3030, 2200), F(3045, 2290), F(3045, 2380), F(3030, 2450), SUMMIT_MKS])
route(id='nas-nedobegat', name='Nás nedobegať', pl='Nás nedobegať (Kieżmarska Bula)', wall=MKS, season=['winter'],
      grade='', wgrade='M5 (M5+/M6-)', len='ok. 180 m, 4 wyciągi', fa='2002', approach='ap-center',
      desc='Krótka zimowa droga na Kežmarskiej bule. Zjazd linią Ľavý Y.',
      startDesc='Skalnym żebrem na lewo od wylotu kotła Weberówki; start na lewo od (zwykle zalodzonego) progu. Do 30 min od schroniska.',
      descent='Zjazdy Ľavým Y.', src=[DT + '2591-kiezmarska-bula-nas-nedobegat-m5'],
      line=[F(2995, 1745), F(3003, 1800), F(3012, 1860), F(3020, 1925)])
route(id='skotska', name='Škótska anabáza', pl='Szkocka Anabaza', wall=MKS, season=['winter'],
      grade='', wgrade='M4+', len='ok. 7 h', fa='2003', approach='ap-center',
      desc='Zimowa droga na Kežmarskiej bule, dwa kluczowe wyciągi w zacięciach, start czasem po lodzie.',
      startDesc='Na Kežmarskiej bule, na lewo od drogi Komínom (Puškáš).', descent='Zjazdy w prawo (łańcuch Ľavý Y).',
      src=[U, DT + '2589-skotska-anabaza-kezmarska-bula'],
      line=[F(3060, 1742), F(3068, 1830), F(3080, 1920), F(3095, 2000), F(3110, 2058)])
route(id='velic', name='Veličova cesta', pl='Droga Veliča', wall=MKS, season=['winter'],
      grade='V+', wgrade='M6+', len='5 wyciągów, ok. 10 h', fa='1985 (zimą)', approach='ap-east',
      desc='Zacięciami na Niemiecką Drabinę, która jest końcem drogi. Pierwszy wyciąg po połogiej płycie, potem ok. 10 m w lewo do zacięcia.',
      startDesc='Prawa strona Szczepanského veže (Kieżmarski Kopiniak), 15 min od schroniska.',
      descent='Niemiecką Drabiną (ringi w kluczowych miejscach) albo zjazdy obok Polskiego Kąta.',
      src=[U, DT + '6258-velicova-cesta-kiezmarska-bula-tatry'],
      line=[F(3188, 1690), F(3186, 1760), F(3182, 1840), F(3178, 1920), F(3172, 1975)])
route(id='polsky-kut', name='Poľský kút', pl='Polski Kąt (Polskie Zacięcie)', wall=MKS, season=['summer', 'winter'],
      grade='IV A0 / RP 4+', wgrade='M6', len='300 m, 9 wyciągów', fa='1978', approach='ap-east',
      desc='Szczepanského veža na lewym skraju ściany. Pierwszy wyciąg 70–80 m łatwą trawą do wielkiego zacięcia, przez zagłębienie w kluczowe zacięcie (M5-, mały okap), dwa wyciągi zacięciem, trawa i trudniejszy ostatni wyciąg.',
      startDesc='U podstawy Szczepanského veže, 15 min od schroniska.', descent='Zjazdy obok drogi (2×60 m) albo Niemiecką Drabiną.',
      src=[U, DT + '44-polski-kut-maly-kiezmarski-szczyt'],
      line=[F(3238, 1684), F(3236, 1760), F(3230, 1850), F(3222, 1930), F(3212, 1990)])
route(id='sz-hrana', name='SZ hrana Malého Kežmarského', pl='Północno-zachodnia grań („Filar Grosza”)', wall='Malý Kežmarský – grzbiet SZ', season=['summer', 'winter'],
      grade='III', len='920 m przewyższenia', fa='1912 (Grósz i in.)', approach='ap-nw',
      desc='Alpejska grań: pola śnieżne, trawa, żleby i krótkie progi. Przez Małą, Pośrednią i Wielką Złotą Kazalnicę na Ušatą vežę, Ušaté sedlo i górną granią na szczyt.',
      startDesc='Podstawa grani tuż na SW od stawu, przy żlebie spod Fľaše; kilka wariantów startu na Malą Ušatą kazateľnicu. 20–30 min od schroniska.',
      descent='Na Huncovské sedlo, żlebem do Huncovskej doliny i czerwonym szlakiem do schroniska, ok. 2 h.',
      src=[UU, DT + '6824-filar-grosza-maly-kiezmarski-szczyt', 'https://tatry.sk/en/severna-stena-maleho-kezmarskeho-stitu'],
      line=NW_RIDGE)
route(id='zulawski', name='Žuławského cesta', pl='Droga Żuławskiego', wall='Malý Kežmarský – grzbiet SZ', season=['summer', 'winter'],
      grade='IV–V', wgrade='M3', len='ok. 150–200 m, 3 h', fa='1949', approach='ap-nw',
      desc='Popularna droga zimowa: środkiem trawiastego żebra Małej Złotej Kazalnicy, lekko w prawo i na grań SZ. Bezpośredni start do drogi granią.',
      startDesc='Stromy próg u podstawy trawiastego żebra; dojście trawersem pod ścianami od żlebu spod Fľaše (35–45 min).',
      descent='Śniegiem w dół i trawersem mocno w prawo do żlebu z Doliny Dzikiej albo zjazdy do żlebu Medený / Závojový ľad.',
      src=[UU, DT + '7726-droga-zulawskiego-maly-kiezmarski-szczyt'],
      line=[foot(2700, 3060, 340), [2690, 3030], [2684, 3000], [2690, 2975], [2700, 2960]])
# Jastrabia veža
JS = [2257, 3783]
route(id='cervene-previsy', name='Červené previsy', pl='Czerwone Przewieszki', wall=JV + ' – ściana JZ', season=['summer'],
      grade='VI A4 / RP 7-/7', len='ok. 200 m, 5–7 wyciągów', fa='1967 (Pochylý, Zrůst)', approach='ap-mzj',
      desc='Płytkim kominem-zagłębieniem do czerwonych okapów, płyta, czerwony „brzuch”, głęboki komin i płyty w kształcie Y; koniec na rampie piarżystej pod szczytem.',
      startDesc='Prawa strona ściany JZ, tam gdzie ściana schodzi najniżej w piarżysko; na prawo wyraźna rysa, na lewo komin Dieškovcov.',
      descent='Kilka metrów na E, piarżystą rampą („galéria”) na Jastrabie sedlo i ścieżką w dół do Červenej doliny i żółtego szlaku (ok. 1 h do stawu).',
      src=['https://tatry.nfo.sk/tlacsteny.php?kod=02610816:Jastrabia-veža:2137', DT + '7082-cervene-previsy-jastrzebia-turnia'],
      line=[foot(2232, 3742, 215), [2236, 3752], [2242, 3762], [2250, 3774], JS])
route(id='jastrab-komin', name='Stará cesta – komínom', pl='Komin Rülkego (Illner–Rülke)', wall=JV + ' – ściana JZ', season=['summer', 'winter'],
      grade='III', len='ok. 1,5 h', fa='1926; zimą 1935', approach='ap-mzj',
      desc='Widoczną z daleka rysą w prawej dolnej części ściany, głębokim kominem, trawą na żebro i na szczyt. Główna linia zjazdowa ściany.',
      startDesc='Pod rysą przecinającą prawą dolną część ściany JZ.', descent='Zjazdy tą samą drogą albo rampą na Jastrabie sedlo.',
      src=['https://tatry.nfo.sk/tlacsteny.php?kod=02610816:Jastrabia-veža:2137', DT + '6991-pietrzak-surdykowski-jastrzebia-turnia'],
      line=[foot(2252, 3735, 200), [2254, 3748], [2256, 3762], [2257, 3773], JS])
route(id='pochyly', name='Pochylého platňa', pl='Płyta Pochylego', wall=JV + ' – ściana JV', season=['summer'],
      grade='VI A4 / RP 8', len='ok. 4 h', fa='1963; RP 1988', approach='ap-jv',
      desc='Białe płyty w górnej trzeciej części ściany JV (600 m, dobra wspinaczka tylko w górnej części). Przespitowana w 2011, wystarczą ekspresy. Też linia zjazdowa.',
      startDesc='U podstawy białych płyt w górnej części ściany JV; dojście ze stawu z prawej z krótkim trawersem III albo półką z poręczówką od ściany JZ.',
      descent='Zjazdy drogą albo rampą na Jastrabie sedlo.', src=['https://tatry.nfo.sk/tlacsteny.php?kod=02610613:Jastrabia-veža:2137'],
      line=[[2300, 3722], [2288, 3740], [2276, 3758], [2266, 3772], JS])
route(id='jet-stream', name='Jet Stream', pl='Jet Stream', wall=JV + ' – ściana JV', season=['summer'],
      grade='10-/10 (VI+ A3+)', len='białe płyty JV', fa='2000; klasycznie 2007', approach='ap-jv',
      desc='Biała, gładka, przewieszona płyta między Pochylým a Kesicki–Wielicki. Jedna z najtrudniejszych dróg w dolinie.',
      startDesc='Białe płyty ściany JV, na prawo od Pochylého platne.', descent='Zjazdy.',
      src=['https://www.miropeto.sk/blog/jet-stream/', DT + '7175-jet-stream-jastrzebia-turnia'],
      line=[[2316, 3734], [2302, 3752], [2288, 3768], [2274, 3780], [2262, 3786]])
route(id='hefty-komarnicki', name='Hefty–Komarnicki', pl='Droga Heftyego i Komarnickiego', wall=JV + ' – ściana JV', season=['summer', 'winter'],
      grade='III', len='ok. 3,5 h', fa='1902', approach='ap-jv',
      desc='Żlebem między Jastrabią vežą a Jastrabím zubem do połowy, w lewo progami i trawą pod czerwoną gładką ścianę, kominem i stromym kuluarem za odpadłą ścianką na trawiastą „ambonę”, pasem trawy na grań E i na szczyt.',
      startDesc='Wylot żlebu między Jastrabią vežą a Jastrabím zubem, podejście od stawu.', descent='Rampą na Jastrabie sedlo i do Červenej doliny.',
      src=['https://tatry.nfo.sk/tlacsteny.php?kod=02610613:Jastrabia-veža:2137'],
      line=[foot(2395, 3730, 150), [2390, 3760], [2370, 3778], [2335, 3785], [2300, 3790], JS])
# Kolový štít
KS = [1456, 3699]
route(id='sadek-zlatnik', name='Stredom steny (Šádek–Zlatník)', pl='Droga Šádka i Zlatníka', wall=KO + ' – ściana JV', season=['summer'],
      grade='V/V+ (dt VI-)', len='ok. 250 m', fa='1950', approach='ap-mz',
      desc='Najpopularniejsza droga ściany, stanowiska na spitach. Pod trzema rzędami okapów, długie trawersy po wielkich płytach do jaskini, trawiasta rynna i biały żleb.',
      startDesc='Wspólny start z drogami 8 i 9; od razu w lewo na półkę ok. 15 m nad podstawą, w lewo nad okapami.',
      descent='Granią S na Čierne sedlo (10 min) i zakosami w dół (30 min).',
      src=['https://tatry.nfo.sk/tlacsteny.php?kod=03060610:Kolový-štít:2418', DT + '6992-sadek-zlatnik-kolowy-szczyt'],
      line=[foot(1585, 3608, 125), [1565, 3612], [1540, 3628], [1510, 3655], [1480, 3682], KS])
route(id='korosadowicz', name='Korosadowicz–Mogilnicki', pl='Droga Korosadowicza i Mogilnickiego', wall=KO + ' – ściana JV', season=['summer', 'winter'],
      grade='IV–V', len='ok. 2 h', fa='1931; zimą 1956', approach='ap-mz',
      desc='Wyraźnym czerwonym kominem na lewo od linii spadku szczytu. Stanowiska uzupełnione w 2025.',
      startDesc='Na lewo od linii spadku szczytu, u wyraźnego czerwonego komina.', descent='Granią S na Čierne sedlo.',
      src=['https://tatry.nfo.sk/tlacsteny.php?kod=03060610:Kolový-štít:2418'],
      line=[foot(1570, 3570, 125), [1540, 3595], [1505, 3630], [1475, 3672], KS])
# Čierny štít
CS = [1594, 3084]
route(id='puskas-pilier', name='Puškášov pilier', pl='Filar Puškáša', wall=CI + ' – ściana JV', season=['summer', 'winter'],
      grade='IV (dt V)', len='220 m', fa='1952', approach='ap-cierny',
      desc='Granią filara na przedwierzchołek i granią na szczyt. Stanowiska na spitach („Tatry bez kladiva”).',
      startDesc='W linii spadku filara, przy rysie, która rozszerza się i zanika pod okapem; pierwszy wyciąg od dolnego końca Nižnej Papirusovej drabiny.',
      descent='Granią i Papirusovą drabiną albo przez Stolarczykovo sedlo.',
      src=['https://tatry.nfo.sk/tlacsteny.php?kod=01030618:Čierny-štít:2434', DT + '6990-filar-puskasa-czarny-szczyt'],
      line=[foot(1735, 3000, 120), [1705, 3018], [1670, 3040], [1635, 3062], [1610, 3076], CS])
route(id='stanislawski-cierny', name='Stanislawského depresia', pl='Droga Stanisławskiego (Czarny)', wall=CI + ' – ściana JV', season=['summer', 'winter'],
      grade='IV-', len='ok. 200 m, 3 h', fa='1929; zimą 1934', approach='ap-cierny',
      desc='Zagłębieniem na lewo od filara Puškáša; od 4. stanowiska lepiej 10 m w prawo na filar i na przedwierzchołek.',
      startDesc='Z rampy na Stolarczykovo sedlo (Papirusova drabina), kilkadziesiąt m na prawo od wylotu komina Papirusovej štrbiny; kierunek: biała blizna 60 m wyżej w linii szczytu.',
      descent='Jak z filara Puškáša.',
      src=['https://tatry.nfo.sk/tlacsteny.php?kod=01030618:Čierny-štít:2434', DT + '7630-droga-stanislawskiego-czarny-szczyt'],
      line=[foot(1712, 2968, 120), [1680, 2990], [1650, 3020], [1620, 3052], CS])
route(id='motyka', name='Motykov komín', pl='Komin Motyki', wall=CI + ' – ściana JV', season=['summer', 'winter'],
      grade='V', len='130 m komin, 1,5 h', fa='1934; zimą 1956', approach='ap-cierny',
      desc='130-metrowy komin w prawej części ściany, wyjście na grań E.',
      startDesc='Prawa część ściany JV, u wylotu komina.', descent='Granią na szczyt albo w dół granią E.',
      src=['https://tatry.nfo.sk/tlacsteny.php?kod=01030618:Čierny-štít:2434'],
      line=[foot(1752, 3045, 115), [1728, 3062], [1705, 3080], [1688, 3100]])
route(id='zavojovy-lad', name='Závojový ľad', pl='Welonowy Lód', wall=FL, season=['winter'],
      grade='', wgrade='WI3–4', len='1 wyciąg', fa='', approach='ap-flasa',
      desc='Lodospad w lewej części progu Doliny Dzikiej (Veľká Zmrzlá dolina). Obok, na lewo, Medený ľad z tego samego żlebu.',
      startDesc='Lewa część progu nad zachodnim brzegiem stawu, u żlebu Fľaše; 20–30 min od schroniska.', descent='Zjazd.',
      src=['https://drytooling.pl/baza/gory/6518-jastrzebia-turnia'],
      line=[foot(2540, 3095, 60), [2532, 3098], [2522, 3101], [2512, 3104]])

A = [
  dict(id='ap-center', time='30–45 min', name='Pod środek ściany N (kocioł Weberówki)', via=[[2925, 3465], [2911, 3290]], to='route:weberovka',
       desc='Ścieżką wzdłuż SE brzegu stawu, potem ścieżką taterników na południe do jej końca (~1570 m), dalej piargiem i moreną pod „Y”. 30–45 min.'),
  dict(id='ap-east', time='15–30 min', name='Pod Szczepanského vežę i Kežmarską bulę', via=[[2925, 3465], [2911, 3290]], to='route:polsky-kut',
       desc='Jak pod środek ściany, z końca ścieżki w lewo (na E) piargami pod lewy skraj ściany. Ok. 15–30 min.'),
  dict(id='ap-nw', time='20–30 min', name='Pod grzbiet SZ (Malá Ušatá kazateľnica)', via=[[2566, 3187]], to='route:sz-hrana',
       desc='Kopczykowaną ścieżką wzdłuż SW brzegu stawu w stronę Fľaše, przed progiem w lewo pod ściany do podstawy grzbietu. 20–30 min.'),
  dict(id='ap-flasa', time='20–30 min', name='Pod próg Fľaše (lodospady)', via=[[2566, 3187]], to='route:zavojovy-lad',
       desc='Kopczykowaną ścieżką wzdłuż SW brzegu stawu pod wodospad Fľaša. Latem łańcuchy po prawej stronie wodospadu, zimą zwykle żlebem (ok. 100 m).'),
  dict(id='ap-cierny', time='1,5–2 h', name='Veľká Zmrzlá dolina pod Čierny štít', via=[[2566, 3187], [2460, 3166], [2120, 3174]], to='route:puskas-pilier', snap=60,
       desc='Przez próg Fľaše (łańcuchy po prawej stronie wodospadu), kopczykowaną ścieżką w górę Doliny Dzikiej, po wypłaszczeniu w lewo na Wyżnie Dzikie Spady pod ścianę JV. 1,5–2 h, start prawie 600 m nad schroniskiem.'),
  dict(id='ap-mz', time='1:15–1:30 h', name='Malá Zmrzlá dolina (Kolový, Jastrabia JZ)', via=[[2566, 3187], [2460, 3166], [2355, 3296], [1777, 3531]], to='route:sadek-zlatnik', snap=60,
       desc='Przez próg Fľaše, potem w prawo poziomą trawiastą półką pod granią E Čierneho štítu (łańcuchy na skalnym progu) na morenowy próg Malej Zmrzlej doliny. Ok. 1,5 h. Zimą alternatywa: żleb lodowy WI2–3 wprost na próg.'),
  dict(id='ap-mzj', time='ok. 1,5 h', name='Malá Zmrzlá dolina pod ścianę JZ Jastrabiej veže', via=[[2566, 3187], [2460, 3166], [2355, 3296], [1777, 3531]], to='route:cervene-previsy', snap=30,
       desc='Jak do Malej Zmrzlej doliny (ok. 1,5 h), potem kawałek w górę doliny i w prawo nad krawędzią progu pod ścianę JZ. Półka z poręczówką łączy ściany JZ i JV.'),
  dict(id='ap-jv', name='Pod ścianę JV Jastrabiej veže', pts=[[3068, 3608], [2985, 3640], [2880, 3650], [2760, 3640], [2640, 3648], [2520, 3668], [2420, 3690], [2340, 3708], 'route:pochyly'],
       desc='Od stawu na prawo (NW) piargami pod ścianę JV, na końcu krótki trawers II–III do płyt. Alternatywnie półką z poręczówką od ściany JZ.'),
]
json.dump({'routes': R, 'approaches': A}, open(sys.argv[1], 'w'), ensure_ascii=False, indent=1)
print(len(R), 'routes')
