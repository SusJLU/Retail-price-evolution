"""Productindeling: maakt van een vrije productnaam een vergelijkbaar product.

Per product bepalen we:
  scope      'vers' (vers vlees & kip) | 'bewerkt' (gehakt, worst, burgers, schnitzels, gourmet) | None (buiten scope)
  diersoort  Kip, Kalkoen, Rund, Varken, Gemengd, Lam, Kalf, Wild, Eend
  product    de snit / het producttype, bijv. 'Kipdijfilet', 'Rundergehakt', 'Speklappen'
  gekruid    gemarineerd/gekruid ja/nee (kipdijfilet naturel ≠ kipdijfilet shoarma-gekruid)
  bio        biologisch ja/nee (alleen bio met bio vergelijken)
  welzijn    Beter Leven-sterren / scharrel waar bekend (informatief, niet hard gekoppeld)
  herkomst   land/ras uit de naam (Iers, Argentijns, Black Angus, ...)
  huismerk   huismerk van de keten ja/nee

De regels zijn bewust leesbaar gehouden: pas ze hier aan als een product verkeerd valt.
"""
import re
import unicodedata

# ---------------------------------------------------------------- tekst

def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = s.replace("–", " ").replace("&", " en ")
    s = re.sub(r"[^a-z0-9%+*'\- ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def rx(p):
    return re.compile(p)

# ---------------------------------------------------------------- buiten scope

# Hard uitsluiten (alles wat geen vers/bewerkt vlees is). Volgorde maakt niet uit.
EXCLUDE = rx(
    r"vegan|vegetari|plantaardig|\bvega\b|\bveg\b|beyond|impossible|garden gourmet|vivera|valess|quorn|tofu|tempeh|"
    r"seitan|\bsoja|planted|vegetarian butcher|like meat|veggie|vegaburger|"
    r"\bvis\b|zalm|kabeljauw|pangasius|tilapia|tonijn|garna|mossel|haring|makreel|forel|koolvis|schol\b|scampi|"
    r"inktvis|kibbeling|lekkerbek|surimi|ansjovis|sardine|zeebaars|dorade|heek|wijting|vissticks|krab|kreeft|"
    r"visburger|fish|paling|tong\b|"
    r"kattenvoer|hondenvoer|kattensnack|hondensnack|\bkat\b|\bhond|kitten|puppy|whiskas|felix|sheba|pedigree|"
    r"friskies|perfect fit|catisfactions|dreamies|frolic|purina|royal canin|\bcesar\b|bonzo|smuldier|brokjes|"
    r"kauwbot|knaagbot|gourmet gold|\bin saus\b|\bin gelei\b|"
    r"soep|bouillon|\bfond\b|\bjus\b|saus\b|maaltijd|ovenschotel|salade|slaatje|pizza|wrap|sandwich|broodje|"
    r"tosti|lasagne|pasta|noodle|nasi goreng|bami goreng|rijst|stamppot|kroket|bitterbal|frikandel|loempia|"
    r"snack|chips|cracker|kruidenmix|kruidenmelange|smaakmaker|\baroma\b|\bolie\b|empanada|pastei|quiche|"
    r"stroganoff|ragout|hachee in|goulash|chili con|sate saus|satesaus|in tomatensaus|in jus|"
    r"worstenbrood|saucijzenbrood|bladerdeeg|croissant|bapao|dim sum|gyoza|tapas|"
    r"\bpate\b|leverworst|smeerworst|rookvlees|pastrami|filet americain|americain|salami|chorizo|"
    r"cervelaat|boterhamworst|leverkaas|\bham\b|achterham|schouderham|beenham|kippenham|"
    r"parmaham|serranoham|prosciutto|coppa|bresaola|fricandel|ossenworst|grillworst|cocktailworst|"
    r"knakworst|knakworstjes|knakkies|unox|hak |gelderse rookworst blik|blik|conserv|in pot|"
    r"flinterdun|plakjes|beleg|gebraden (kip|gehakt|fricandeau|rosbief)|rosbief|gerookte (kip|kalkoen|eend)|"
    r"(kip|kalkoen|eenden)\w* gerookt|gerookte \w*borstfilet|kipfilet beleg|"
    r"eieren|\bei\b|\bboter\b|spread|dip\b|mayo|"
    r"tv-|\blamp|\bled\b|accu|kussen|deken|matras|speelgoed|schoen|\bjas\b|\bbier\b|\bijs\b|taart|advocaat|"
    r"olvarit|\bbaby|\b\d+m\d+\b|soup|\bwok\b|wokgemak|\bpho\b|baguette|panini|samosa|\bpita\b|\bbrood\b|"
    r"figuur|bucket|\bknorr|\bmora\b|johma|kipkorn|hertog|\bhert bier|maaltijdpakket|kerrie\b|\bsal\b|"
    r"wc[- ]?eend|rosewood|chewy|\bbone\b|mon petit|augurk|spruiten|bloemkool|spinazie|fijn gehakt|gehakte (knoflook|ui|uien|peterselie|kruiden)|"
    r"knoflook|oesterzwam|\bzwam|kroepoek|pudding|schotel|vers aan tafel|\bkit\b|\biglo\b|\bmaggi\b|nasischijf|\bnasi\b|\bbami\b|"
    r"babi pangang|puree|met groente|groentenmix|mix voor|lochtman|rendang|coertjens|tartaar bites|gehakt gebraden|"
    r"muscle meat|high protein meal|gnocchi|risotto|macaroni|gratin|tijgernoot|duyvis|\bnoten\b|pinda|mosterd\b|erwten|"
    r"marinade|conimex|chicken tonight|tauge|prikker|sorbo|worstenbr|groenteschnitzel|gedroogde worst|"
    r"\bhonig\b|bakplaat|seamore|zeewier|oetker|pistache|"
    r"gegrild gehakt|gekookte worst|kookworst|droge worst|voorgegaard|\bsticks\b|"
    r"ovenschot|\bwrap|tortilla|burrito|taco|nacho|wraps|spring roll|kipcorn|kaassouffle|croquet|kaasfondue|elektrisch|-\d{5,}|\blays\b|doritos|pringles|\bpie\b"
)

# Categorieën van de bron die zeker buiten scope zijn
EXCLUDE_CATEGORY = rx(
    r"vleeswaren|vleesconserven|visconserven|\bvis\b|vegetarisch|vegan|ovenschotel|maaltijd|salade|"
    r"broodbeleg|tapas|snacks?"
)

# ---------------------------------------------------------------- diersoort

SPECIES = [  # (diersoort, regex) — eerste treffer wint, specifiek vóór algemeen
    ("Gemengd", rx(r"duitse biefstuk|half[- ]?om[- ]?half|gemengd gehakt|slavink|blinde vink|\bvinken\b|gehaktbal|gourmet|fondue|"
                   r"grillpakket|bbq[- ]?pakket|steengrill|mixed grill|varkens- of kip")),
    ("Kalkoen", rx(r"kalkoen")),
    ("Eend", rx(r"\beend")),
    ("Lam", rx(r"\blam\b|\blams|lamb|merguez|lamsvlees")),
    ("Kalf", rx(r"\bkalf|\bkalfs|veal")),
    ("Wild", rx(r"\bherten|\bhert\b|hinde|\bree\b|reebout|reerug|wildzwijn|zwijn|fazant|parelhoen|konijn|haas\s*peper|hazen|"
                r"struisvogel|kangoeroe|\bwild\b")),
    ("Kip", rx(r"\bkip|kippen|scharrelkip|chicken|\bhaantje|kuiken|drumstick|kipster")),
    ("Rund", rx(r"\brund|runder|biefstuk|entrecote|rib[- ]?eye|tournedos|ossenhaas|sukade|riblap|"
                r"\bbeef\b|angus|wagyu|hereford|ossenstaart|tartaar|carpaccio|t-bone|picanha|bavette|flank|"
                r"cote de boeuf|tomahawk|chuck|brisket|klapstuk|stoofvlees|draadjesvlees|hamburger|"
                r"steak tartare|rumpsteak|sirloin|kogelbiefstuk|stooflap|runderlap|hachee")),
    ("Varken", rx(r"varken|speklap|\bspek|buikspek|procureur|karbonade|hamlap|hamschijf|fricandeau|varkenshaas|"
                  r"spare ?ribs|\bribs\b|krabbetjes|pork|bacon|shoarma|gyros|nasi|bami|rookworst|braadworst|"
                  r"saucijs|chipolata|schnitzel|filetlap|rollade|oester|medaillon|iberico|presa|secreto|pluma|"
                  r"schouderkarbonade|ribkarbonade|hamblok|hamreep|zonvarken|\bworst|satevlees|sate\b|"
                  r"buik met zwoerd|\bbuik\b|kotelet|pulled pork|gehakt")),
]

# ---------------------------------------------------------------- product per diersoort
# (product, scope, regex). scope: 'vers' of 'bewerkt'. Eerste treffer wint.
P = lambda name, scope, pat: (name, scope, rx(pat))

PRODUCTS = {
    "Kip": [
        P("Kipgehakt", "bewerkt", r"kipgehakt|kip gehakt|gehakt.*kip"),
        P("Kipburger", "bewerkt", r"burger"),
        P("Kipnuggets", "bewerkt", r"nugg|crispy chicken|kipkrokant|krokantjes"),
        P("Kippeling / kipbites", "bewerkt", r"kippeling|kipbites|kip bites|borrelhap|kipreepjes gepaneerd|kippenreepjes gepaneerd"),
        P("Kipkluifjes", "bewerkt", r"kluif"),
        P("Kip cordon bleu", "bewerkt", r"cordon"),
        P("Kipschnitzel", "bewerkt", r"schnit"),
        P("Kipworst / chipolata", "bewerkt", r"worst|chipolata|saucij|braadworst"),
        P("Kipgehaktballen", "bewerkt", r"gehaktbal"),
        P("Kip shoarma / gyros / kebab", "vers", r"shoarma|shawarma|gyros|kebab|doner"),
        P("Kipsaté / spiesen", "vers", r"sate\b|sate |satevlees|spies|spiez|brochette"),
        P("Kipdijfilet reepjes / blokjes", "vers", r"dij\w*\s*(filet)?\s*-?(reepjes|blokjes|stukjes)|dijfiletreepjes|dijfiletblokjes"),
        P("Kipdijfilet", "vers", r"kip\w*dij\w*filet|dijfilet|kipdij(?!en)|dijvlees"),
        P("Kippenboutfilet", "vers", r"boutfilet"),
        P("Kipfilethaasjes", "vers", r"haasjes|filethaas|kiphaas|kipfilethaas"),
        P("Kipfilet reepjes / blokjes", "vers", r"(filet|kip)\s*-?(reepjes|blokjes|stukjes|roerbak|fajita)|"
                                                  r"filetreepjes|filetblokjes|kipblokjes|kipreepjes"),
        P("Kippendijen (met bot)", "vers", r"kippendij|kipdijen|dijen"),
        P("Drumsticks / kippenpoten", "vers", r"drumstick|kippenpoot|kippenpoten|onderpoot|kippenbeen|braadstick"),
        P("Kippenlever", "vers", r"lever"),
        P("Kiprollade", "vers", r"rollade"),
        P("Kippenbouten", "vers", r"kippenbout|kipbout|\bbout|bovenpoot"),
        P("Kippenvleugels", "vers", r"vleugel|wings|kipwing"),
        P("Halve kip", "vers", r"halve kip"),
        P("Hele kip", "vers", r"hele kip|kip heel|braadkip|soepkip|haantje|^kip$"),
        P("Kipfilet", "vers", r"filet|kipsteak|kip steak|kippenborst|borstfilet"),
        P("Kip overig", "vers", r"."),
    ],
    "Kalkoen": [
        P("Kalkoenfilet", "vers", r"filet|borst|schnitzel|reepjes|blokjes"),
        P("Kalkoen overig", "vers", r"."),
    ],
    "Eend": [P("Eendenborst / -bout", "vers", r".")],
    "Rund": [
        P("Rundergehakt mager", "bewerkt", r"(extra |half)?mager.*gehakt|gehakt.*mager|minder vet.*gehakt|gehakt.*minder vet"),
        P("Rundergehaktballen", "bewerkt", r"gehaktbal"),
        P("Rundergehakt", "bewerkt", r"gehakt|mince"),
        P("Hamburgers (rund)", "bewerkt", r"burger"),
        P("Runderworst", "bewerkt", r"worst|saucij|chipolata"),
        P("Runderschnitzel", "bewerkt", r"schnitzel"),
        P("Ossenhaas / tournedos", "vers", r"tournedos|ossenhaas|haasbiefstuk|filet mignon|chateaubriand"),
        P("Entrecote", "vers", r"entrecote"),
        P("Ribeye", "vers", r"rib[- ]?eye|ribstuk|cote de boeuf|tomahawk"),
        P("Steak (picanha, bavette, flank, ...)", "vers", r"picanha|bavette|flank|t-bone|chuck|denver|sirloin|"
                                                          r"rumpsteak|striploin|flat iron|hanger"),
        P("Tartaar / carpaccio", "vers", r"tartaar|tartare|carpaccio"),
        P("Biefstuk", "vers", r"biefstuk|steak|kogel"),
        P("Stoofvlees / runderlappen", "vers", r"stoof|sukade|riblap|runderlap|klapstuk|hachee|draadjes|schenkel|"
                                                r"lappen|ossenstaart|sucade|stooflap|stoofpot"),
        P("Runderreepjes / poulet", "vers", r"reepjes|blokjes|poulet|stukjes|roerbak|fajita|shoarma|gyros|kebab"),
        P("Rollade (rund)", "vers", r"rollade|braadstuk|rosbief"),
        P("Rund overig", "vers", r"."),
    ],
    "Varken": [
        P("Varkensgehakt", "bewerkt", r"gehakt"),
        P("Hamburgers (varken)", "bewerkt", r"burger"),
        P("Rookworst", "bewerkt", r"rookworst|rookwurst"),
        P("Braadworst / saucijzen", "bewerkt", r"worst|saucij|chipolata|bratwurst|merguez"),
        P("Varkens cordon bleu", "bewerkt", r"cordon"),
        P("Varkensschnitzel", "bewerkt", r"schnitzel"),
        P("Varkenshaas", "vers", r"varkenshaas|haasje|tenderloin|\bhaas\b"),
        P("Speklappen", "vers", r"speklap"),
        P("Spekblokjes / -reepjes / bacon", "vers", r"spek\s*(blokjes|reepjes)|spekjes|bacon|ontbijtspek"),
        P("Buikspek / ribs", "vers", r"buikspek|\bbuik\b|spare ?ribs|\bribs\b|krabbetjes|pork belly|zwoerd"),
        P("Karbonade", "vers", r"karbonade|kotelet|kotelet"),
        P("Procureur", "vers", r"procureur"),
        P("Hamlappen / filetlappen", "vers", r"hamlap|hamschijf|filetlap|lapjes|lappen|varkenslap|fricandeau"),
        P("Varkensfilet / oesters", "vers", r"varkensfilet|\bfilet|oester|medaillon|steak|presa|secreto|pluma"),
        P("Shoarma / gyros (varken)", "vers", r"shoarma|shawarma|gyros|kebab|doner"),
        P("Saté / spiesen (varken)", "vers", r"sate|spies|spiez|brochette"),
        P("Varkensreepjes / blokjes", "vers", r"nasi|bami|reepjes|blokjes|stukjes|roerbak|poulet|hamblok|hamreep"),
        P("Varkensrollade", "vers", r"rollade|braadstuk|gebraad"),
        P("Pulled pork", "vers", r"pulled"),
        P("Varken overig", "vers", r"."),
    ],
    "Gemengd": [
        P("Gemengd overig", "bewerkt", r"gehaktbrood|gehaktschnitzel|gehaktstaaf|gehaktrol"),
        P("Hamburgers (gemengd)", "bewerkt", r"duitse biefstuk|hamburger"),
        P("Half-om-half gehakt", "bewerkt", r"gehakt(?!bal)"),
        P("Gehaktballen", "bewerkt", r"gehaktbal"),
        P("Slavinken / blinde vinken", "bewerkt", r"slavink|vink"),
        P("Gourmet / fondue / grillpakket", "bewerkt", r"gourmet|fondue|grill|bbq|steengrill|mixed"),
        P("Schnitzel (varken of kip)", "bewerkt", r"schnitzel"),
        P("Gemengd overig", "bewerkt", r"."),
    ],
    "Lam": [
        P("Lamsgehakt / -burger", "bewerkt", r"gehakt|burger|kofta|kofte"),
        P("Lamsworst / merguez", "bewerkt", r"worst|merguez"),
        P("Lamskoteletten / -rack", "vers", r"kotelet|karbonade|rack|carre|chop"),
        P("Lamsbout", "vers", r"bout|schenkel"),
        P("Lamsfilet / -rugfilet", "vers", r"filet|rug|haas|steak"),
        P("Lam overig", "vers", r"."),
    ],
    "Kalf": [
        P("Kalfsgehakt / -burger", "bewerkt", r"gehakt|burger"),
        P("Kalfsschnitzel", "bewerkt", r"schnitzel"),
        P("Kalfsvlees", "vers", r"."),
    ],
    "Wild": [P("Wild", "vers", r".")],
}

# ---------------------------------------------------------------- kenmerken

SEASONED = rx(
    r"gekruid|gemarineerd|marinade|gepeperd|kruiden|provencaals|paprika|knoflook|pittig|spicy|sweet chili|"
    r"teriyaki|tandoori|\bbbq\b|barbecue|honing|mosterd|kerrie|curry|cajun|mexica|italia|griek|oosters|piri|"
    r"jalape|chili|ketjap|tuinkruid|peper|rozemarijn|tijm|citroen|smokey|smoky|arizona|koreaans|thais|indisch|"
    r"indonesisch|bali|hot\b|ras el|zigeuner|hawai|kebabkruiden|shoarmakruiden|saus|glazed|crispy|krokant|"
    r"gepaneerd|panko|parmezaan|uien|tomaat|pesto|spek(?=omwikkeld)|omwikkeld|gevuld|a la minute|roasted|"
    r"gegrild|gerookt|lemon|herb|sriracha|harissa|bulgogi|gyros|yakitori|tikka|masala|rendang|madras|"
    r"chimichurri|black pepper|zout en peper|oregano|basilicum|tijm|\bgem\b|\bgema\b|\bgemar\b|\bgek\b|truf"
)
INHERENTLY_SEASONED = rx(r"shoarma|gyros|kebab|sate|worst|chipolata|nugget|cordon|gourmet|fondue|slavink|vink|"
                         r"gehaktbal|burger|nasi|bami|pulled")
BIO = rx(r"biologisch|\bbio\b|\bbio\+|biologische|\beko\b|organic|demeter")
SCHARREL = rx(r"scharrel|vrije uitloop|kip van morgen|volwaard|kipster|nieuw hollands|plofvrij|weidevlees|weidekip")
STARS = rx(r"beter leven\s*\**\s*(\d)|(\d)\s*ster|\bbl\s*(\d)|beter leven(\*+)")
LEAN = rx(r"mager|minder vet|light\b|5% vet|10% vet")

ORIGIN = [
    ("Ierland", rx(r"\bier(se|s)\b|ierland|irish")),
    ("Argentinië", rx(r"argentij|argentin")),
    ("Uruguay", rx(r"uruguay")),
    ("Brazilië", rx(r"brazil")),
    ("Australië", rx(r"australi|aussie")),
    ("Nieuw-Zeeland", rx(r"nieuw[- ]zeeland|new zealand|\bnz\b")),
    ("Verenigd Koninkrijk", rx(r"schot(se|s)|schotland|welsh|engels|brits")),
    ("Duitsland", rx(r"duits")),
    ("België", rx(r"belgisch|belgie")),
    ("Frankrijk", rx(r"fran(se|s)\b|frankrijk")),
    ("Spanje", rx(r"spaan|spanje|iberico")),
    ("Denemarken", rx(r"deens|denemarken")),
    ("Verenigde Staten", rx(r"amerikaans|\busa\b|\bus\b")),
    ("Nederland", rx(r"hollands|nederlands|\bnl\b|limburgs|brabants|gelders|fries|zeeuws|drents|achterhoek|veluws")),
]
BREED = rx(r"black angus|angus|wagyu|hereford|limousin|blonde d'aquitaine|charolais|holstein|iberico|duroc|"
           r"galloway|highland|simmental|piemontese|kobe")

A_BRANDS = rx(
    r"^(wahid|marhaba|firat|lochtman|hollands glorie|gelders goed|zandvliet|unox|hak|iglo|knorr|mora|johma|kips|"
    r"kuhne|gebr|hertog|zwanenberg|limbourgois|slagers kwaliteit|smulders|ter beek|kipster|volwaard|de hoeve|"
    r"nieuw hollands|brandt|grutto|lekker en anders|oerlekker|kemper|polderhoen|rondeel|fairfood|mertens|"
    r"weidenaar|compaxo|proef|casa modena|mekkafood|el bakkali|halal|bleijlevens|wiltshire|lamb weston|"
    r"emmi|gooische|beemster|westland|hellema|tante|oma|chef select|bk|meatless|the dutch|ekro|vion|"
    r"de groene weg|groene weg|livar|duroc|blaq|zonvarken|good farming|rechtstreex|kip van|vleeschmeesters)\b"
)

PRIVATE_LABEL = {
    "Jumbo": rx(r"^jumbo\b"),
    "Plus": rx(r"\bplus\b"),
    "Dirk": rx(r"^(1 de beste|bio\+|vleeschmeesters?|dirk|g'woon|bio )"),
    "DekaMarkt": rx(r"^(dekavers|deka|1 de beste|bio\+|g'woon)"),
    "Spar": rx(r"^(spar|1 de beste|bio\+|g'woon)"),
    "Vomar": rx(r"^(vomar|1 de beste|bio\+|g'woon)"),
    "Albert Heijn": rx(r"^ah\b"),
}
# Bij deze ketens is alles zonder herkenbaar A-merk huismerk (Aldi, Lidl; Dirk/DekaMarkt verkopen vers vlees vaak zonder merknaam)
DEFAULT_PRIVATE = {"Aldi", "Lidl", "Dirk", "DekaMarkt"}


def welfare(name_n, logos):
    stars = None
    for l in (logos or "").split("|"):
        m = re.search(r"beter leven\s*(\d)", l.lower())
        if m:
            stars = max(stars or 0, int(m.group(1)))
    if stars is None:
        m = STARS.search(name_n)
        if m:
            g = [x for x in m.groups() if x]
            if g:
                stars = len(g[0]) if g[0].startswith("*") else int(g[0])
    bio = bool(BIO.search(name_n)) or "biolog" in (logos or "").lower()
    if bio:
        return "Biologisch"
    if stars:
        return f"Beter Leven {stars} ster" + ("ren" if stars > 1 else "")
    if SCHARREL.search(name_n):
        return "Scharrel / BL1-niveau"
    return "Onbekend"


def is_private_label(store, name, brand):
    n, b = norm(name), norm(brand)
    if store in PRIVATE_LABEL and (PRIVATE_LABEL[store].search(n) or PRIVATE_LABEL[store].search(b)):
        return True
    if A_BRANDS.search(n) or (b and A_BRANDS.search(b)):
        return False
    if store == "Aldi":  # Aldi zet een (sub)merk als brandName; A-merken herkennen we hierboven
        return True
    if store in DEFAULT_PRIVATE:
        return not b or bool(PRIVATE_LABEL.get(store) and PRIVATE_LABEL[store].search(b))
    return False


def category_excluded(cat):
    """Bronnen met een betrouwbare categorie (Aldi, Dirk, DekaMarkt, Plus): sluit vleeswaren, vis, vega en maaltijden uit.
    Plus geeft een pad ('Vlees, kip > Ovenschotel vlees, kip'): dan telt het laatste deel. Meerdere categorieën
    (Dirk: 'biologische-vlees-kip-vleeswaren|vlugklaar') -> alleen uitsluiten als ze allemaal buiten scope zijn."""
    if not cat or norm(cat) in ("vlees vis en vega", "vlees vis vega"):  # Jumbo: alleen de hoofdcategorie
        return False
    segs = [cat.split(">")[-1]] if ">" in cat else cat.split("|")
    segs = [norm(x) for x in segs if x.strip()]
    bad = lambda x: bool(EXCLUDE_CATEGORY.search(x)) and "biologische" not in x
    return bool(segs) and all(bad(x) for x in segs)


NOT_MATCHABLE = rx(r"overig|^wild$|^kalfsvlees$")


def classify(row):
    """Geeft een dict met indeling, of {'scope': None, 'reden': ...} als het product buiten scope valt."""
    name = row.get("name") or ""
    n = norm(name).replace("ongekruid", "naturel").replace("niet gekruid", "naturel")
    cat = norm(row.get("source_category") or "")
    out = {"scope": None, "diersoort": None, "product": None}
    if EXCLUDE.search(n):
        out["reden"] = "uitgesloten (naam)"
        return out
    if category_excluded(row.get("source_category") or ""):
        out["reden"] = "uitgesloten (categorie)"
        return out
    species = None
    for sp, pat in SPECIES:
        if pat.search(n):
            species = sp
            break
    if species is None:
        out["reden"] = "geen vleessoort herkend"
        return out
    # 'kip' wint van varken/rund als beide voorkomen, tenzij het een gemengd product is
    if species == "Gemengd" and re.search(r"gehaktbal|schnitzel|slavink|burger", n) and not re.search(r"half|gemengd|varkens- of kip", n):
        for sp2, pat2 in (("Rund", r"\brund|runder|beef"), ("Kip", r"\bkip|kippen"), ("Kalkoen", r"kalkoen"),
                          ("Lam", r"\blam|lams"), ("Kalf", r"kalf"), ("Varken", r"varken")):
            if re.search(pat2, n):
                species = sp2
                break
    if species in ("Rund", "Varken") and re.search(r"\bkip|kippen", n) and not re.search(r"varkens- of kip", n):
        species = "Kip"
    if species == "Varken" and re.search(r"\brund|runder|\bbeef\b", n):
        species = "Rund"
    if species == "Varken" and re.search(r"^(jumbo |plus |dirk |spar |vomar |lidl |aldi )?gehakt|\bgehakt\b(?!.*(varken))", n) \
            and not re.search(r"varkensgehakt", n):
        species = "Gemengd"
    if species == "Rund" and re.search(r"^(\w+ )?hamburgers?\b", n) and not re.search(r"rund|runder|beef|angus|wagyu", n):
        species = "Gemengd" if not re.search(r"burger.*rund", n) else "Rund"
    product, scope = None, None
    for prod, sc, pat in PRODUCTS[species]:
        if pat.search(n):
            product, scope = prod, sc
            break
    if species == "Gemengd" and product == "Gemengd overig" and re.search(r"burger", n):
        product, scope = "Hamburgers (gemengd)", "bewerkt"
    if not product:
        out["reden"] = "geen product herkend"
        return out
    if row.get("source") == "checkjebon" and NOT_MATCHABLE.search(product.lower()):
        # Zonder categorie uit de bron is 'overig' vooral ruis (soep, babyvoeding, maaltijden): weglaten.
        out["reden"] = "uitgesloten (checkjebon: geen herkenbaar vleesproduct)"
        return out
    w, price = row.get("weight_g"), row.get("price")
    if product == "Kipfilet" and w and w <= 175 and ((price and price / w * 1000 > 24) or re.search(
            r"tuinkruid|provencaals|pittig|naturel|kerrie|sweet chili|jalape|bieslook|peper|roasted|gegrild", n)):
        out["reden"] = "uitgesloten (kipfilet als beleg: klein pak, hoge kiloprijs)"
        return out
    seasoned = bool(SEASONED.search(n)) and not INHERENTLY_SEASONED.search(product.lower())
    origin = next((c for c, pat in ORIGIN if pat.search(n)), "")
    breed = BREED.search(n)
    return {
        "scope": scope,
        "diersoort": species,
        "product": product,
        "gekruid": seasoned,
        "bio": welfare(n, row.get("logos")) == "Biologisch",
        "welzijn": welfare(n, row.get("logos")),
        "mager": bool(LEAN.search(n)),
        "herkomst": origin,
        "ras": breed.group(0).title() if breed else "",
        "huismerk": is_private_label(row.get("store"), name, row.get("brand") or ""),
        "koppelbaar": not NOT_MATCHABLE.search(product.lower()),
    }
