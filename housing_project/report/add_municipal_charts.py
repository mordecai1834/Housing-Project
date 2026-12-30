from openpyxl.chart import BarChart, Reference
from report.loaders import logger


def add_municipal_charts(ws, t4_start: int, t4_end: int):
    try:
        c_inc = BarChart()
        c_inc.type = "col"
        c_inc.style = 11
        c_inc.title = "Household Income Distribution"
        c_inc.y_axis.title = "Households"
        c_inc.x_axis.title = "Income Bracket"
        c_inc.width = 16
        c_inc.height = 9
        
        data = Reference(ws, min_col=2, min_row=t4_start, max_row=t4_end)
        cats = Reference(ws, min_col=1, min_row=t4_start, max_row=t4_end)
        c_inc.add_data(data, titles_from_data=False)
        c_inc.set_categories(cats)
        c_inc.legend = None
        ws.add_chart(c_inc, "F4")
    except Exception as e:
        logger.warning(f"Could not build municipal chart on {ws.title}: {e}")
