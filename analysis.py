"""Turn a finder result into a market map workbook (with live formulas) and an HTML map."""
import html
import json
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L

F = "Arial"
H = Font(name=F, bold=True, color="FFFFFF")
HF = PatternFill("solid", fgColor="1F3864")
B = Font(name=F)
BB = Font(name=F, bold=True)
I = Font(name=F, italic=True, color="595959")
thin = Side(style="thin", color="BFBFBF")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)


def _header(ws, row, cols, widths):
    for j, (c, w) in enumerate(zip(cols, widths), start=1):
        cell = ws.cell(row=row, column=j, value=c)
        cell.font, cell.fill, cell.border = H, HF, BOX
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[L(j)].width = w


def _table(ws, start, df, cols):
    for i, rec in enumerate(df[cols].itertuples(index=False), start=start):
        for j, v in enumerate(rec, start=1):
            c = ws.cell(row=i, column=j, value=None if v != v else v)  # NaN -> blank
            c.font, c.border = B, BOX


def in_market(df):
    return df[(df["drop_reason"] == "") & (df["in_market"] == "Y")].copy()


def build_workbook(df, market_name, path):
    m = in_market(df)
    review = df[(df["drop_reason"] == "") & (df["in_market"] == "?")]
    excluded = df[(df["drop_reason"] != "") | (df["in_market"] == "N")]
    wb = Workbook()

    # ---- Stores (in market) ----
    st = wb.active
    st.title = "Stores"
    cols = ["name", "brand", "address", "review_count", "rating", "website", "primary_type", "found_by"]
    hdr = ["Name", "Brand / owner", "Address", "Google reviews", "Rating", "Website",
           "Google type", "Found by search", "Review share"]
    _header(st, 1, hdr, [34, 24, 40, 11, 8, 30, 18, 30, 10])
    _table(st, 2, m, cols)
    n = len(m)
    last = n + 1
    for r in range(2, last + 1):
        c = st.cell(row=r, column=9, value=f"=IF(SUM($D$2:$D${last})=0,0,D{r}/SUM($D$2:$D${last}))")
        c.number_format, c.font, c.border = "0.0%", B, BOX
    st.freeze_panes = "A2"

    # ---- Brands (owner-level shares) ----
    br = wb.create_sheet("Brands")
    brands = (m.groupby("brand")["review_count"].sum().sort_values(ascending=False).index.tolist())
    _header(br, 1, ["Brand / owner", "Locations", "Google reviews", "Review share", "Share² (HHI pts)"],
            [34, 10, 13, 12, 14])
    for i, b in enumerate(brands, start=2):
        br.cell(row=i, column=1, value=b).font = B
        br.cell(row=i, column=2, value=f'=COUNTIF(Stores!$B$2:$B${last},A{i})')
        br.cell(row=i, column=3, value=f'=SUMIF(Stores!$B$2:$B${last},A{i},Stores!$D$2:$D${last})')
        br.cell(row=i, column=4, value=f'=IF(SUM($C$2:$C${len(brands)+1})=0,0,C{i}/SUM($C$2:$C${len(brands)+1}))')
        br.cell(row=i, column=5, value=f"=(D{i}*100)^2")
        br.cell(row=i, column=4).number_format = "0.0%"
        br.cell(row=i, column=5).number_format = "#,##0"
        for j in range(1, 6):
            br.cell(row=i, column=j).border = BOX
            br.cell(row=i, column=j).font = B
    bl = len(brands) + 1
    br.freeze_panes = "A2"

    # ---- Summary ----
    sm = wb.create_sheet("Summary", 0)
    sm.column_dimensions["A"].width = 38
    sm.column_dimensions["B"].width = 16
    sm.column_dimensions["C"].width = 70
    sm["A1"] = f"Market map: {market_name}"
    sm["A1"].font = Font(name=F, bold=True, size=14)
    sm["A2"] = f"Built {date.today().isoformat()} from Google Places data. Shares are estimates based on review counts."
    sm["A2"].font = I
    rows = [
        ("Stores in market", f"=COUNTA(Stores!A2:A{last})", "0", "Locations that passed the relevance filter."),
        ("Distinct brands / owners", f"=COUNTA(Brands!A2:A{bl})", "0", "Chains with many locations count once."),
        ("Total Google reviews", f"=SUM(Stores!D2:D{last})", "#,##0", "Stand-in for total customer volume."),
        ("Top brand share", f"=MAX(Brands!D2:D{bl})", "0.0%", "Largest owner's share of reviews."),
        ("CR4 (top 4 brands' share)", f"=SUM(Brands!D2:D{min(5, bl)})", "0.0%", "Combined review share of the 4 largest owners."),
        ("HHI", f"=SUM(Brands!E2:E{bl})", "#,##0", "Sum of squared shares. Under 1,000 fragmented; over 1,800 concentrated."),
        ("Read", f'=IF(B9<1000,"Fragmented",IF(B9<=1800,"Moderately concentrated","Highly concentrated"))', None,
         "Based on HHI, using US merger guideline thresholds."),
        ("Places to review (?)", len(review), "0", "Found by search but not clearly in the market. Check the Review tab."),
    ]
    sm["A3"] = "Metric"; sm["B3"] = "Value"; sm["C3"] = "What it means"
    for c in ("A3", "B3", "C3"):
        sm[c].font, sm[c].fill = H, HF
    for i, (a, f, fmt, note) in enumerate(rows, start=4):
        sm.cell(row=i, column=1, value=a).font = BB
        c = sm.cell(row=i, column=2, value=f)
        c.font = B
        if fmt:
            c.number_format = fmt
        sm.cell(row=i, column=3, value=note).font = I
        for j in range(1, 4):
            sm.cell(row=i, column=j).border = BOX
    sm["A14"] = "Limits"
    sm["A14"].font = BB
    notes = [
        "Review share is a stand-in for revenue share, not a measurement of it. Older stores and stores that ask for reviews look bigger.",
        "Only Google Maps listings are included. Stores with no listing are missed.",
        "The relevance filter uses names and Google categories. Check the Review and Excluded tabs before drawing conclusions.",
    ]
    for i, t in enumerate(notes, start=15):
        sm.cell(row=i, column=1, value="• " + t).font = B

    # ---- Review / Excluded ----
    for title, part, extra in (("Review", review, None), ("Excluded", excluded, "drop_reason")):
        ws = wb.create_sheet(title)
        c2 = ["name", "address", "review_count", "primary_type", "website", "found_by"] + ([extra] if extra else [])
        h2 = ["Name", "Address", "Google reviews", "Google type", "Website", "Found by search"] + (["Why excluded"] if extra else [])
        _header(ws, 1, h2, [34, 40, 11, 18, 30, 30, 20][:len(h2)])
        p = part.copy()
        if extra:
            p[extra] = p.apply(lambda r: r["drop_reason"] or "not in market (name/type)", axis=1)
        _table(ws, 2, p, c2)
        ws.freeze_panes = "A2"
    wb.save(path)
    return {"stores": n, "brands": len(brands), "review": len(review)}


def metrics(df):
    """Python-side numbers for the app's headline tiles (the workbook recomputes them with formulas)."""
    m = in_market(df)
    tot = m["review_count"].sum()
    if not tot:
        return {"stores": len(m), "brands": 0, "cr4": 0, "hhi": 0, "top": []}
    s = (m.groupby("brand")["review_count"].sum() / tot).sort_values(ascending=False)
    return {"stores": len(m), "brands": len(s), "cr4": float(s.head(4).sum()),
            "hhi": float(((s * 100) ** 2).sum()), "top": list(s.head(8).items())}


def build_map(df, market_name, path):
    m = in_market(df).dropna(subset=["lat", "lng"])
    top = m.groupby("brand")["review_count"].sum().sort_values(ascending=False).head(6).index.tolist()
    palette = ["#2563eb", "#dc2626", "#16a34a", "#d97706", "#7c3aed", "#0891b2"]
    pts = []
    for r in m.itertuples():
        color = palette[top.index(r.brand)] if r.brand in top else "#6b7280"
        pts.append({"lat": r.lat, "lng": r.lng, "r": max(5, min(28, (r.review_count or 0) ** 0.5)),
                    "c": color, "t": f"<b>{html.escape(r.name)}</b><br>{html.escape(r.address)}<br>{r.review_count} reviews"})
    legend = "".join(f'<div><span style="background:{palette[i]}"></span>{html.escape(b)}</div>' for i, b in enumerate(top))
    legend += '<div><span style="background:#6b7280"></span>Other</div>'
    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(market_name)} map</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>body{{margin:0;font-family:Arial,sans-serif}}#m{{height:100vh}}
.lg{{position:absolute;top:10px;right:10px;z-index:999;background:#fff;padding:10px 12px;border-radius:6px;font-size:13px;box-shadow:0 1px 4px #0003}}
.lg span{{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px}}</style></head>
<body><div id="m"></div><div class="lg"><b>{html.escape(market_name)}</b><br><small>Circle size = Google reviews</small>{legend}</div>
<script>const p={json.dumps(pts)};const m=L.map('m');
L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',{{attribution:'&copy; OpenStreetMap'}}).addTo(m);
const g=p.map(x=>L.circleMarker([x.lat,x.lng],{{radius:x.r,color:x.c,fillColor:x.c,fillOpacity:.45,weight:1}}).bindPopup(x.t).addTo(m));
if(g.length)m.fitBounds(L.featureGroup(g).getBounds().pad(.1));else m.setView([40.3,-111.7],10);</script></body></html>"""
    open(path, "w", encoding="utf-8").write(doc)
