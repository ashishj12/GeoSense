from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

pdf = Canvas("method-note.pdf", pagesize=A4)
pdf.setTitle("GeoSense | Satellite change analysis")
ink = "#192B30"
teal = "#17665D"


def label(x, y, s, size=11, color=ink, bold=False):
    pdf.setFillColor(color)
    pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    pdf.drawString(x, y, s)


def page(n, title, subtitle, sections):
    label(46, 791, "GeoSense", 15, teal, True)
    label(372, 792, "METHOD NOTE     /     0" + str(n) + "    OF    03", 10, teal, True)
    pdf.setStrokeColor(teal)
    pdf.line(46, 775, 548, 775)
    label(46, 730, title, 25, ink, True)
    label(46, 704, subtitle, 12, teal)
    y = 660
    for heading, body in sections:
        label(46, y, heading, 14, teal, True)
        y -= 23
        for line in simpleSplit(body, "Helvetica", 11.5, 492):
            label(46, y, line, 11.5)
            y -= 16
        y -= 18
    if y < 30:
        raise ValueError((n, y))
    pdf.line(46, 55, 548, 55)
    label(46, 34, "Satellite change analysis     /     Proof of concept", 10)
    label(423, 34, "15 December 2026", 10)
    pdf.showPage()


page(
    1,
    "Choosing comparable observations",
    "All periods are evaluated in UTC. Every reported image date comes from a catalog item.",
    [
        (
            "Location and scale",
            "Plain pairs are latitude then longitude. GeoJSON and WKT use longitude first. GeoSense buffers points in local UTM and retains supplied polygon boundaries. The 250 m outer ring provides map context. A local grid limits projection distortion. Polar sites, antimeridian crossings and excessive areas are declined.",
        ),
        (
            "Time policy",
            'Explicit windows take priority. For "since" a year, the preceding year supplies the baseline. For "after", the named year supplies it. The follow-up uses the last complete year within the manifest end if available. Without dates, compare the last two complete years. A dated event selects adjacent calendar years. "Latest" requests a 45-day lookback compared with 365 days earlier.',
        ),
        (
            "Search and alignment",
            "Microsoft Planetary Computer STAC searches intersect the study bounds. Compare a shared calendar month, favoring local summer for full years. Retry missing pairs within budget. Allow one more search for sparse pairs. Rank optical items by scene cloud cover, then item ID. Read signed COG windows, warp continuous bands bilinearly and categories by nearest neighbor. Mosaic same-day coverage, then take the pixel median across up to three dates per period by default.",
        ),
        (
            "Optical screening",
            "Use Sentinel-2 L2A at 20 m. Keep SCL classes 4, 5 and 6 only. Earlier periods or a failed quality search can use Landsat Collection 2 L2 at 30 m for both periods. Reject QA_PIXEL bits 0-5 and any QA_RADSAT value above zero. Use reflectance metadata or documented scale and offset defaults. Even screened images may contain haze, snow edges and mixed land cover.",
        ),
        (
            "Comparable support",
            "At least 70% of study pixels must be usable on a retained date. Measure changes on the finite intersection of composites. Require 70% common coverage for broad indicators. Water quality instead requires water in both periods. Missing pixels never count as dry land.",
        ),
    ],
)
page(
    2,
    "From reflectance to change",
    "D(a, b) = (a - b) / (a + b). Require nonnegative inputs and a denominator above 0.000001.",
    [
        (
            "Water and vegetation",
            "MNDWI = D(green, SWIR1). Values above zero are classified as water. Multiply counts by the absolute affine determinant and divide by 10,000 for hectares. Report mean NDVI = D(NIR, red). Water surface area does not directly measure water level.",
        ),
        (
            "Built land and disturbance",
            "NDBI = D(SWIR1, NIR). Count pixels above zero outside water with NDVI below 0.3. Dry bare soil can resemble development. NBR = D(NIR, SWIR2). A pre minus post NBR above 0.1 marks candidate burn hectares. The baseline compares with itself, so its reference area is zero by definition. Harvest, drought and clearing can mimic fire.",
        ),
        (
            "Water quality",
            "Mean NDTI = D(red, green) and NDCI = D(red edge, red) are unitless proxies, sensitive to shallow beds and atmospheric effects. Neither yields a concentration. Landsat lacks the required Sentinel-2 red-edge band.",
        ),
        (
            "Radar inundation",
            "Match Sentinel-1 RTC VV by relative orbit, pass and instrument mode. Convert positive gamma-nought power to dB with 10 log10. Use a 3 by 3 median filter and classify below -17 dB on the 30 m grid. Exclude JRC occurrence of at least 90% and DEM slopes of at least 0.15. This screens steep terrain but cannot eliminate radar shadow. Forests, urban surfaces and seasonal water can cause errors. The result is a sampled inundation proxy, not an event maximum.",
        ),
        (
            "Sensitivity and interpretation",
            "Compare after minus before. Report the largest of summed within-period scene IQRs, threshold perturbation effects (+/-0.05 or +/-2 dB), and a spatial term. For areas this includes half the neighboring edge pixels and a one-pixel floor. For indices use spatial standard deviation of pixel changes. This is a sensitivity estimate. Single dates cannot establish temporal spread. Changes within sensitivity are inconclusive.",
        ),
    ],
)
page(
    3,
    "River evidence and review",
    "A mapped feature, a physical observation and a recorded edit answer different questions.",
    [
        (
            "Location evidence",
            "Query OpenStreetMap waterway lines through Esri in Europe with Sandre ROE and Global Dam Watch candidates. A unique candidate within 150 m can anchor the analysis. Otherwise a requested location may support an exploratory reach. Optional Overpass snapshots can provide dated map context where access is permitted. Map edits and inventory updates alone cannot establish a physical removal.",
        ),
        (
            "Directed reaches",
            "Clip lines, split at intersections and merge unbranched segments. Sample Copernicus DEM at both ends. Orient a line from higher to lower terrain only with at least 2 m of separation. Connect coincident vertices and split at the projected candidate within 50 m. Trace each direction for up to 1.5 km, bounded by radius. Stop at junctions. Reject cycles, ambiguous snaps and reaches below 60 m. Buildings, flat water and bridges can distort elevations.",
        ),
        (
            "Water path and hydrology",
            "Buffer each reach by 60 m and exclude overlap. Divide wetted area by reach length for an inundation-width proxy. Four-neighbor water components must touch 45 m neighborhoods at the snap and both ends to establish a path. Compare seven preceding days of ERA5 precipitation via Open-Meteo for the middle selected date in each period. Flag differences over the greater of 5 mm or 25% of the larger sum. Rainfall cannot replace discharge or establish causation.",
        ),
        (
            "Timing and review",
            "Independently reviewed observations can bound a transition from the last old state to the first new state. Dove Cliff and Vezins records separate publication dates from reported works. Missing or conflicting support, small objects, fewer than nine common pixels, unresolved flow, unmatched hydrology and fewer than three dates trigger review. High confidence requires complete support, at least 90% common coverage and changes beyond twice sensitivity. These bands have no ground-truth calibration.",
        ),
        (
            "Reproducibility",
            "Inspect the JSONL records, item dates, bands and source IDs with the SHA-256 named layers. Display median green or NIR reflectance, or VV in dB, with a shared stretch. Compare masks separately. Change polygons preserve direction. See docs/DATA_AND_LICENSES.md for source links and terms.",
        ),
    ],
)
pdf.save()
