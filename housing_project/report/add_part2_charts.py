from openpyxl.chart import BarChart, Reference
from report.loaders import logger


def add_part2_charts(ws_proj, ws_rent):
    try:
        c_perm = BarChart()
        c_perm.type = "col"
        c_perm.grouping = "stacked"
        c_perm.overlap = 100
        c_perm.title = "Rock County Annual Building Permits by Structure Type (2014-2025)"
        c_perm.style = 10
        c_perm.y_axis.title = "Units Authorized"
        c_perm.x_axis.title = "Year"
        c_perm.width = 18
        c_perm.height = 10
        
        data_p = Reference(ws_proj, min_col=2, min_row=6, max_col=5, max_row=18)
        cats_p = Reference(ws_proj, min_col=1, min_row=7, max_row=18)
        c_perm.add_data(data_p, titles_from_data=True)
        c_perm.set_categories(cats_p)
        ws_proj.add_chart(c_perm, "H6")
    except Exception as e:
        logger.warning(f"Could not build Projections Excel chart: {e}")
