from openpyxl.chart import LineChart, Reference
from report.loaders import logger


def add_part1_charts(ws):
    try:
        chart = LineChart()
        chart.title = "Rock County Home Value & Median Listing Price Appreciation"
        chart.style = 13
        chart.y_axis.title = "Price / Value ($)"
        chart.x_axis.title = "Year / Vintage"
        chart.width = 18
        chart.height = 10
        
        data = Reference(ws, min_col=2, min_row=18, max_row=28)
        cats = Reference(ws, min_col=1, min_row=18, max_row=28)
        chart.add_data(data, titles_from_data=False)
        chart.set_categories(cats)
        ws.add_chart(chart, "G4")
    except Exception as e:
        logger.warning(f"Could not build Part 1 Excel chart: {e}")
