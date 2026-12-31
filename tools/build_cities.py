"""Build film/maps/cities.js and film/maps/cities-cc.js: the districts of much visited cities. Maintainers only.

    uv run --with duckdb tools/build_cities.py        reads Overture Maps once (some minutes) and writes both files

The borders come from the divisions of Overture Maps (https://docs.overturemaps.org/guides/divisions), a monthly file that
anyone may read. No map server is asked. Every border says where Overture has it from, and that decides the file:

    cities.js      OpenStreetMap, ODbL 1.0
    cities-cc.js   geoBoundaries, CC BY 4.0

One line below is one district: the name in the data, the English name when it differs, the Korean name."""

import os
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor

from shapely import from_wkb
from shapely.ops import unary_union

import areas  # moves to film/maps
import common

RELEASE = "2026-12-16.0"
OVERTURE = "read_parquet('s3://overturemaps-us-west-2/release/" + RELEASE + "/theme={}/type={}/*', hive_partitioning=1)"
SAVED = "raw/overture-cities.parquet"

# id | English | Korean | country | middle of the city: longitude, latitude | districts
CITIES = """
osaka|Osaka|오사카|JP|135.50,34.68|北区:Kita:기타구 都島区:Miyakojima:미야코지마구 福島区:Fukushima:후쿠시마구 此花区:Konohana:고노하나구 中央区:Chuo:주오구 西区:Nishi:니시구 港区:Minato:미나토구 大正区:Taisho:다이쇼구 天王寺区:Tennoji:덴노지구 浪速区:Naniwa:나니와구 西淀川区:Nishiyodogawa:니시요도가와구 淀川区:Yodogawa:요도가와구 東淀川区:Higashiyodogawa:히가시요도가와구 東成区:Higashinari:히가시나리구 生野区:Ikuno:이쿠노구 旭区:Asahi:아사히구 城東区:Joto:조토구 鶴見区:Tsurumi:쓰루미구 阿倍野区:Abeno:아베노구 住之江区:Suminoe:스미노에구 住吉区:Sumiyoshi:스미요시구 東住吉区:Higashisumiyoshi:히가시스미요시구 平野区:Hirano:히라노구 西成区:Nishinari:니시나리구
kyoto|Kyoto|교토|JP|135.76,35.01|北区:Kita:기타구 上京区:Kamigyo:가미교구 左京区:Sakyo:사쿄구 中京区:Nakagyo:나카교구 東山区:Higashiyama:히가시야마구 下京区:Shimogyo:시모교구 南区:Minami:미나미구 右京区:Ukyo:우쿄구 伏見区:Fushimi:후시미구 山科区:Yamashina:야마시나구 西京区:Nishikyo:니시쿄구
kobe|Kobe|고베|JP|135.19,34.69|東灘区:Higashinada:히가시나다구 灘区:Nada:나다구 兵庫区:Hyogo:효고구 長田区:Nagata:나가타구 須磨区:Suma:스마구 垂水区:Tarumi:다루미구 北区:Kita:기타구 中央区:Chuo:주오구 西区:Nishi:니시구
nagoya|Nagoya|나고야|JP|136.91,35.16|千種区:Chikusa:지쿠사구 東区:Higashi:히가시구 北区:Kita:기타구 西区:Nishi:니시구 中村区:Nakamura:나카무라구 中区:Naka:나카구 昭和区:Showa:쇼와구 瑞穂区:Mizuho:미즈호구 熱田区:Atsuta:아쓰타구 中川区:Nakagawa:나카가와구 港区:Minato:미나토구 南区:Minami:미나미구 守山区:Moriyama:모리야마구 緑区:Midori:미도리구 名東区:Meito:메이토구 天白区:Tempaku:덴파쿠구
yokohama|Yokohama|요코하마|JP|139.62,35.45|鶴見区:Tsurumi:쓰루미구 神奈川区:Kanagawa:가나가와구 西区:Nishi:니시구 中区:Naka:나카구 南区:Minami:미나미구 保土ヶ谷区:Hodogaya:호도가야구 磯子区:Isogo:이소고구 金沢区:Kanazawa:가나자와구 港北区:Kohoku:고호쿠구 戸塚区:Totsuka:도쓰카구 港南区:Konan:고난구 旭区:Asahi:아사히구 緑区:Midori:미도리구 瀬谷区:Seya:세야구 栄区:Sakae:사카에구 泉区:Izumi:이즈미구 青葉区:Aoba:아오바구 都筑区:Tsuzuki:쓰즈키구 川崎区:Kawasaki:가와사키구 幸区:Saiwai:사이와이구 中原区:Nakahara:나카하라구 高津区:Takatsu:다카쓰구 多摩区:Tama:다마구 宮前区:Miyamae:미야마에구 麻生区:Asao:아사오구
fukuoka|Fukuoka|후쿠오카|JP|130.40,33.59|東区:Higashi:히가시구 博多区:Hakata:하카타구 中央区:Chuo:주오구 南区:Minami:미나미구 西区:Nishi:니시구 城南区:Jonan:조난구 早良区:Sawara:사와라구
sapporo|Sapporo|삿포로|JP|141.35,43.06|中央区:Chuo:주오구 北区:Kita:기타구 東区:Higashi:히가시구 白石区:Shiroishi:시로이시구 豊平区:Toyohira:도요히라구 南区:Minami:미나미구 西区:Nishi:니시구 厚別区:Atsubetsu:아쓰베쓰구 手稲区:Teine:데이네구 清田区:Kiyota:기요타구
hiroshima|Hiroshima|히로시마|JP|132.45,34.39|中区:Naka:나카구 東区:Higashi:히가시구 南区:Minami:미나미구 西区:Nishi:니시구 安佐南区:Asaminami:아사미나미구 安佐北区:Asakita:아사키타구 安芸区:Aki:아키구 佐伯区:Saeki:사에키구
sendai|Sendai|센다이|JP|140.87,38.26|青葉区:Aoba:아오바구 宮城野区:Miyagino:미야기노구 若林区:Wakabayashi:와카바야시구 太白区:Taihaku:다이하쿠구 泉区:Izumi:이즈미구
taipei|Taipei|타이베이|TW|121.54,25.05|中正區:Zhongzheng:중정구 大同區:Datong:다퉁구 中山區:Zhongshan:중산구 松山區:Songshan:쑹산구 大安區:Da'an:다안구 萬華區:Wanhua:완화구 信義區:Xinyi:신이구 士林區:Shilin:스린구 北投區:Beitou:베이터우구 內湖區:Neihu:네이후구 南港區:Nangang:난강구 文山區:Wenshan:원산구 板橋區:Banqiao:반차오구 三重區:Sanchong:싼충구 中和區:Zhonghe:중허구 永和區:Yonghe:융허구 新莊區:Xinzhuang:신좡구 新店區:Xindian:신뎬구 土城區:Tucheng:투청구 蘆洲區:Luzhou:루저우구 汐止區:Xizhi:시즈구 淡水區:Tamsui:단수이구 八里區:Bali:바리구 五股區:Wugu:우구구 泰山區:Taishan:타이산구 林口區:Linkou:린커우구 深坑區:Shenkeng:선컹구 石碇區:Shiding:스딩구 瑞芳區:Ruifang:루이팡구 平溪區:Pingxi:핑시구 雙溪區:Shuangxi:솽시구 貢寮區:Gongliao:궁랴오구 金山區:Jinshan:진산구 萬里區:Wanli:완리구 三芝區:Sanzhi:싼즈구 石門區:Shimen:스먼구 樹林區:Shulin:수린구 鶯歌區:Yingge:잉거구 三峽區:Sanxia:싼샤구 坪林區:Pinglin:핑린구 烏來區:Wulai:우라이구
hongkong|Hong Kong|홍콩|HK|114.17,22.30|中西區_Central_and_Western_District:Central_and_Western:센트럴 灣仔區_Wan_Chai_District:Wan_Chai:완차이구 東區_Eastern_District:Eastern:동구 南區_Southern_District:Southern:남구 油尖旺區_Yau_Tsim_Mong_District:Yau_Tsim_Mong:야우침몽구 深水埗區_Sham_Shui_Po_District:Sham_Shui_Po:삼수이포구 九龍城區_Kowloon_City_District:Kowloon_City:카오룽시티구 黃大仙區_Wong_Tai_Sin_District:Wong_Tai_Sin:웡타이신구 觀塘區_Kwun_Tong_District:Kwun_Tong:쿤통구 葵青區_Kwai_Tsing_District:Kwai_Tsing:콰이칭구 荃灣區_Tsuen_Wan_District:Tsuen_Wan:췬완구 屯門區_Tuen_Mun_District:Tuen_Mun:튄문구 元朗區_Yuen_Long_District:Yuen_Long:윈롱구 北區_North_District:North:북구 大埔區_Tai_Po_District:Tai_Po:타이포구 沙田區_Sha_Tin_District:Sha_Tin:샤틴구 西貢區_Sai_Kung_District:Sai_Kung:사이쿵구 離島區_Islands_District:Islands:섬_지역
singapore|Singapore|싱가포르|SG|103.84,1.30|Ang_Mo_Kio::앙모키오 Bedok::베독 Bishan::비샨 Boon_Lay::분레이 Bukit_Batok::부킷바톡 Bukit_Merah::부킷메라 Bukit_Panjang::부킷판장 Bukit_Timah::부킷티마 Central_Water_Catchment::중앙_집수구역 Changi::창이 Changi_Bay::창이베이 Choa_Chu_Kang::초아추캉 Clementi::클레멘티 Downtown_Core::다운타운코어 Geylang::겔랑 Hougang::호우강 Jurong_East::주롱이스트 Jurong_West::주롱웨스트 Kallang::칼랑 Lim_Chu_Kang::림추캉 Mandai::만다이 Marina_East::마리나이스트 Marina_South::마리나사우스 Marine_Parade::마린퍼레이드 Museum::뮤지엄 Newton::뉴턴 North-Eastern_Islands::북동부_섬 Novena::노베나 Orchard::오차드 Outram::우트람 Pasir_Ris::파시르리스 Paya_Lebar::파야레바 Pioneer::파이오니어 Punggol::풍골 Queenstown::퀸스타운 River_Valley::리버밸리 Rochor::로초르 Seletar::셀레타 Sembawang::셈바왕 Sengkang::셍캉 Serangoon::세랑군 Simpang::심팡 Singapore_River::싱가포르강 Southern_Islands::남부_섬 Straits_View::스트레이츠뷰 Sungei_Kadut::숭게이카두트 Tampines::탐피니스 Tanglin::탕린 Tengah::텡가 Toa_Payoh::토아파요 Tuas::투아스 Western_Islands::서부_섬 Western_Water_Catchment::서부_집수구역 Woodlands::우드랜즈 Yishun::이슌
bangkok|Bangkok|방콕|TH|100.53,13.75|Phra_Nakhon::프라나콘 Dusit::두싯 Nong_Chok::농촉 Bang_Rak::방락 Bang_Khen::방켄 Bang_Kapi::방까삐 Pathum_Wan::빠툼완 Pom_Prap_Sattru_Phai:Pom_Prap:뽐쁘랍 Phra_Khanong::프라카농 Min_Buri::민부리 Lat_Krabang::랏끄라방 Yan_Nawa::얀나와 Samphanthawong::삼판타웡 Phaya_Thai::파야타이 Thon_Buri::톤부리 Bangkok_Yai::방콕야이 Huai_Khwang::후아이쾅 Khlong_San::클롱산 Taling_Chan::딸링찬 Bangkok_Noi::방콕노이 Bang_Khun_Thian::방쿤티안 Phasi_Charoen::파시짜른 Nong_Khaem::농캠 Rat_Burana::랏부라나 Bang_Phlat::방플랏 Din_Daeng::딘댕 Bueng_Kum::븡꿈 Sathon::사톤 Bang_Sue::방스 Chatuchak::짜뚜짝 Bang_Kho_Laem::방코램 Prawet::쁘라웻 Khlong_Toei::클롱떠이 Suan_Luang::쑤안루앙 Chom_Thong::쫌통 Don_Mueang::돈므앙 Ratchathewi::랏차테위 Lat_Phrao::랏프라오 Vadhana:Watthana:왓타나 Bang_Khae::방캐 Lak_Si::락씨 Sai_Mai::싸이마이 Khan_Na_Yao::칸나야오 Saphan_Sung::싸판쑹 Wang_Thonglang::왕통랑 Khlong_Sam_Wa::클롱쌈와 Bang_Na::방나 Thawi_Watthana::타위왓타나 Thung_Khru::퉁크루 Bang_Bon::방본
london|London|런던|GB|-0.12,51.51|City_of_London::시티오브런던 Westminster::웨스트민스터 Camden::캠던 Islington::이즐링턴 Hackney::해크니 Tower_Hamlets::타워햄리츠 Southwark::서더크 Lambeth::램버스 Wandsworth::완즈워스 Hammersmith_and_Fulham:Hammersmith:해머스미스 Kensington_and_Chelsea:Kensington:켄싱턴 Greenwich::그리니치 Lewisham::루이셤 Newham::뉴엄 Waltham_Forest::월섬포리스트 Haringey::해링게이 Barnet::바넷 Brent::브렌트 Ealing::일링 Hounslow::하운즐로 Richmond_upon_Thames:Richmond:리치먼드 Kingston_upon_Thames:Kingston:킹스턴 Merton::머턴 Sutton::서턴 Croydon::크로이던 Bromley::브롬리 Bexley::벡슬리 Havering::헤이버링 Barking_and_Dagenham:Barking:바킹 Redbridge::레드브리지 Enfield::엔필드 Harrow::해로 Hillingdon::힐링던
paris|Paris|파리|FR|2.345,48.86|@arrondissements
berlin|Berlin|베를린|DE|13.40,52.52|Mitte::미테 Friedrichshain-Kreuzberg:Kreuzberg:크로이츠베르크 Pankow::판코 Charlottenburg-Wilmersdorf:Charlottenburg:샤를로텐부르크 Spandau::슈판다우 Steglitz-Zehlendorf:Steglitz:슈테글리츠 Tempelhof-Schöneberg:Tempelhof:템펠호프 Neukölln::노이쾰른 Treptow-Köpenick:Treptow:트렙토 Marzahn-Hellersdorf:Marzahn:마르찬 Lichtenberg::리히텐베르크 Reinickendorf::라이니켄도르프
munich|Munich|뮌헨|DE|11.57,48.14|Altstadt-Lehel:Altstadt:알트슈타트 Ludwigsvorstadt-Isarvorstadt:Ludwigsvorstadt:루트비히스포어슈타트 Maxvorstadt::막스포어슈타트 Schwabing-West::슈바빙베스트 Au-Haidhausen:Haidhausen:하이트하우젠 Sendling::젠틀링 Sendling-Westpark:Westpark:베스트파르크 Schwanthalerhöhe::슈반탈러회에 Neuhausen-Nymphenburg:Nymphenburg:님펜부르크 Moosach::모자흐 Milbertshofen-Am_Hart:Milbertshofen:밀베르츠호펜 Schwabing-Freimann:Freimann:프라이만 Bogenhausen::보겐하우젠 Berg_am_Laim::베르크암라임 Trudering-Riem:Trudering:트루더링 Ramersdorf-Perlach:Ramersdorf:라머스도르프 Obergiesing-Fasangarten:Obergiesing:오버기징 Untergiesing-Harlaching:Untergiesing:운터기징 Thalkirchen-Obersendling-Forstenried-Fürstenried-Solln:Thalkirchen:탈키르헨 Hadern::하데른 Pasing-Obermenzing:Pasing:파징 Aubing-Lochhausen-Langwied:Aubing:아우빙 Allach-Untermenzing:Allach:알라흐 Feldmoching-Hasenbergl:Feldmoching:펠트모힝 Laim::라임
rome|Rome|로마|IT|12.49,41.90|Roma_I:Municipio_I:1구 Roma_II:Municipio_II:2구 Roma_III:Municipio_III:3구 Roma_IV:Municipio_IV:4구 Roma_V:Municipio_V:5구 Roma_VI:Municipio_VI:6구 Roma_VII:Municipio_VII:7구 Roma_VIII:Municipio_VIII:8구 Roma_IX:Municipio_IX:9구 Roma_X:Municipio_X:10구 Roma_XI:Municipio_XI:11구 Roma_XII:Municipio_XII:12구 Roma_XIII:Municipio_XIII:13구 Roma_XIV:Municipio_XIV:14구 Roma_XV:Municipio_XV:15구
barcelona|Barcelona|바르셀로나|ES|2.16,41.39|Ciutat_Vella::시우타트베야 l'Eixample:Eixample:에이샴플라 Sants-Montjuïc:Montjuic:몬주이크 les_Corts:Les_Corts:레스코르츠 Sarrià_-_Sant_Gervasi:Sarria:사리아 Gràcia::그라시아 Horta-Guinardó:Horta:오르타 Nou_Barris::노우바리스 Sant_Andreu::산안드레우 Sant_Martí::산마르티
madrid|Madrid|마드리드|ES|-3.70,40.42|Centro::센트로 Arganzuela::아르간수엘라 Retiro::레티로 Salamanca::살라망카 Chamartín::차마르틴 Tetuán::테투안 Chamberí::참베리 Moncloa-Aravaca:Moncloa:몽클로아 Latina::라티나 Carabanchel::카라반첼 Usera::우세라 Puente_de_Vallecas:Vallecas:바예카스 Moratalaz::모라탈라스 Ciudad_Lineal::시우다드리네알 Hortaleza::오르탈레사 Villaverde::비야베르데 Villa_de_Vallecas::비야데바예카스 Vicálvaro::비칼바로 San_Blas_-_Canillejas:San_Blas:산블라스 Barajas::바라하스 Fuencarral-El_Pardo:Fuencarral:푸엔카랄
lisbon|Lisbon|리스본|PT|-9.14,38.73|Ajuda::아주다 Alcântara::알칸타라 Alvalade::알발라드 Areeiro::아레이루 Arroios::아호이오스 Avenidas_Novas::아베니다스노바스 Beato::베아투 Belém::벨렝 Benfica::벤피카 Campo_de_Ourique::캄푸드오리크 Campolide::캄폴리드 Carnide::카르니드 Estrela::이스트렐라 Lumiar::루미아르 Marvila::마르빌라 Misericórdia::미제리코르디아 Olivais::올리바이스 Parque_das_Nações::파르크다스나송이스 Penha_de_França::페냐드프란사 Santa_Clara::산타클라라 Santa_Maria_Maior::산타마리아마이오르 Santo_António::산투안토니우 São_Domingos_de_Benfica::상도밍구스드벤피카 São_Vicente::상비센트
amsterdam|Amsterdam|암스테르담|NL|4.90,52.37|Centrum::센트륌 West::베스트 Nieuw-West::니우베스트 Zuid::자위트 Oost::오스트 Noord::노르트 Zuidoost::자위도스트 Westpoort::베스트포르트
istanbul|Istanbul|이스탄불|TR|28.97,41.02|Fatih::파티흐 Beyoğlu::베이올루 Şişli::시슐리 Beşiktaş::베식타시 Kâğıthane::캬으트하네 Sarıyer::사르예르 Eyüpsultan:Eyup:에위프 Gaziosmanpaşa::가지오스만파샤 Bayrampaşa::바이람파샤 Zeytinburnu::제이틴부르누 Bakırköy::바크르쾨이 Bahçelievler::바흐첼리에블레르 Güngören::귕괴렌 Esenler::에센레르 Bağcılar::바즐라르 Sultangazi::술탄가지 Küçükçekmece::퀴취크체크메제 Avcılar::아브즐라르 Başakşehir::바샥셰히르 Esenyurt::에센유르트 Beylikdüzü::베일릭뒤쥐 Büyükçekmece::뷔위크체크메제 Arnavutköy::아르나부트쾨이 Üsküdar::위스퀴다르 Kadıköy::카드쾨이 Ataşehir::아타셰히르 Ümraniye::윔라니예 Maltepe::말테페 Kartal::카르탈 Pendik::펜디크 Tuzla::투즐라 Sancaktepe::산작테페 Sultanbeyli::술탄베일리 Çekmeköy::체크메쾨이 Beykoz::베이코즈 Adalar:Princes'_Islands:프린스_제도
"""
ORDINAL = {1: "1st", 2: "2nd", 3: "3rd"}
NOTICE = {
    "cities.js": "// District borders (c) OpenStreetMap contributors, https://www.openstreetmap.org/copyright, through Overture Maps.\n"
    "// Open Database License 1.0: https://opendatacommons.org/licenses/odbl/1-0/ . Not under the MIT licence of the code.\n"
    "// Simplified and partly renamed for this project with tools/build_cities.py.\n",
    "cities-cc.js": "// District borders from geoBoundaries, https://www.geoboundaries.org, through Overture Maps.\n"
    "// CC BY 4.0: https://creativecommons.org/licenses/by/4.0/ . Not under the MIT licence of the code.\n"
    "// Simplified and partly renamed for this project with tools/build_cities.py.\n",
}


def plain(name):
    """The pencil font has no accents: Neukölln -> Neukolln."""
    name = name.translate(str.maketrans({"ı": "i", "ß": "ss", "ø": "o"}))
    return "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c))


def table():
    for line in CITIES.strip().split("\n"):
        key, en, ko, country, middle, rest = line.split("|")
        if rest == "@arrondissements":
            rows = [
                (f"Paris {n}{'er' if n == 1 else 'e'} Arrondissement", f"{ORDINAL.get(n, f'{n}th')} district", f"{n}구")
                for n in range(1, 21)
            ]
        else:
            rows = [[x.replace("_", " ") for x in d.split(":")] for d in rest.split()]
        yield key, [en, ko], country, [float(v) for v in middle.split(",")], [(a, b or plain(a), c) for a, b, c in rows]


def overture(select, path):
    import duckdb

    db = duckdb.connect()
    db.execute("install httpfs; load httpfs; install spatial; load spatial; set s3_region='us-west-2'; set memory_limit='2GB'")
    db.execute(f"copy ({select}) to '{path}.part' (format parquet)")
    db.close()
    os.replace(path + ".part", path)


def download():
    wanted = {n for *_, rows in table() for n, _, _ in rows}
    names = ", ".join("'" + n.replace("'", "''") + "'" for n in sorted(wanted))
    near = " or ".join(
        f"(country='{c}' and bbox.xmin<{x + 0.5} and bbox.xmax>{x - 0.5} and bbox.ymin<{y + 0.5} and bbox.ymax>{y - 0.5})"
        for _, _, c, (x, y), _ in table()
    )
    overture(
        f"""select names.primary as name, country, sources[1].dataset as source, ST_AsWKB(geometry) as wkb
        from {OVERTURE.format("divisions", "division_area")} where is_land and subtype not in ('country', 'dependency')
        and names.primary in ({names}) and ({near}) order by id""",
        SAVED,
    )


def sea(key, middle):
    """The sea around a city. OpenStreetMap's borders run far out into it."""
    import duckdb

    path, (x, y) = f"raw/sea-{key}.parquet", middle
    if not os.path.exists(path):
        overture(
            f"""select ST_AsWKB(geometry) as wkb from {OVERTURE.format("base", "water")} where subtype = 'ocean'
            and bbox.xmin<{x + 1} and bbox.xmax>{x - 1} and bbox.ymin<{y + 1} and bbox.ymax>{y - 1} order by id""",
            path,
        )
    return unary_union(
        [from_wkb(bytes(w)).buffer(0) for (w,) in duckdb.connect().execute("select wkb from read_parquet(?)", [path]).fetchall()]
    )


def main():
    import duckdb

    if not os.path.exists(SAVED) or "--fresh" in sys.argv:
        download()
    packs = {name: {} for name in NOTICE}
    taken = {i["n"] for pack in areas.read_packs("areas.js").values() for i in pack["list"]}
    pool = ThreadPoolExecutor(3)
    seas = {key: pool.submit(sea, key, middle) for key, _, country, middle, _ in table() if country not in ("GB", "TH")}
    for key, city, country, middle, rows in table():
        found, sources = [], set()
        for name, en, ko in rows:
            same = (
                duckdb.connect()
                .execute("select source, wkb from read_parquet(?) where country = ? and name = ?", [SAVED, country, name])
                .fetchall()
            )
            shapes = [(s, from_wkb(bytes(w)).buffer(0)) for s, w in same]
            if not shapes:
                raise SystemExit(f"{city[0]}: no border called {name}")
            # several cities have a North: take the one of this city, and the whole district when its centre has the same name
            away = [common.km(middle, g.centroid.coords[0]) for _, g in shapes]
            source, g = max((x for x, d in zip(shapes, away) if d < min(away) + 8), key=lambda x: x[1].area)
            if common.km(middle, g.centroid.coords[0]) > 60:
                raise SystemExit(f"{city[0]}: {name} is far away")
            sources.add(source)
            found.append((en, ko, g))
        if len(sources) != 1:
            raise SystemExit(f"{city[0]}: borders from more than one source: {sources}")
        osm = sources == {"OpenStreetMap"}
        if osm:
            water = seas[key].result()
            found = [(en, ko, dry) for en, ko, g in found if not (dry := g.difference(water)).is_empty]
        b = unary_union([g for _, _, g in found]).bounds
        tol = max(0.0003, min(0.0015, (b[2] - b[0]) / 700))
        pack = {
            "name": city,
            "list": [areas.item(areas.unique(en, city[0], taken), g, tol, label=en, ko=ko) for en, ko, g in found],
            "under": 1,
        }
        pack["osm" if osm else "cc"] = 1
        packs["cities.js" if osm else "cities-cc.js"][key] = pack
        print(f"{city[0]:<12}{len(found):>3} districts  {'OpenStreetMap' if osm else 'geoBoundaries'}")
    for name, p in packs.items():
        areas.save(name, p, NOTICE[name])
        print(name, f"{os.path.getsize(name) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
