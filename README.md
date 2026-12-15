# GitHub Codespaces ♥️ Jupyter Notebooks

## Order analytics demo

Generate a reproducible sample of 1,500 orders from the last 12 months:

```bash
python generate_data.py
```

Analyze the generated `orders.csv` and save product profitability, customer RFM,
monthly trend, and marketing-channel summaries as CSV files in `reports/`:

```bash
python analytics.py
```

Both scripts accept paths and data sizes through command-line options; run
`python generate_data.py --help` or `python analytics.py --help` for details.

Start the interactive dashboard locally after generating the sample CSV:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

The dashboard opens in a browser and also accepts an uploaded order CSV.

Profit treats delivered orders as revenue, subtracts product cost for every
placed order, and subtracts shipping for delivered and returned orders. RFM
frequency counts all placed orders, monetary value includes delivered revenue
only. Customers with no order in the last 90 days are at risk; VIP customers
have at least five orders and spend in the top quartile, new customers have
one order and are not at risk, and other customers are classified as loyal.

Welcome to your shiny new codespace! We've got everything fired up and running for you to explore Python and Jupyter notebooks.

You've got a blank canvas to work on from a git perspective as well. There's a single initial commit with what you're seeing right now - where you go from here is up to you!

Everything you do here is contained within this one codespace. There is no repository on GitHub yet. If and when you’re ready you can click "Publish Branch" and we’ll create your repository and push up your project. If you were just exploring then and have no further need for this code then you can simply delete your codespace and it's gone forever.
