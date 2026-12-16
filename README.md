# Market Mapper

Maps every competitor in a local market from Google Maps data: who they are, how big they are (by review share), and how concentrated the market is (CR4 and HHI). Outputs an Excel market map with live formulas, an interactive map, and the raw data.

## Files
- `app.py`: the web app (Streamlit)
- `finder.py`: finds businesses with the Google Places API and filters them to the market
- `analysis.py`: builds the Excel market map and the HTML map
- `markets.py`: market presets (search terms, cities, keywords). Add a market by copying an entry.
- `run_market.py`: command-line version: `python run_market.py "Dentists (Utah County)" out`
- `samples/`: saved market results the app can show without an API key

## Run on your computer
```
pip install -r requirements.txt
streamlit run app.py
```
Put your key in `places_key.txt` next to `run_market.py`, or set `GOOGLE_PLACES_API_KEY`, to run new searches.

## Put it online (free, Streamlit Community Cloud)
1. Create a GitHub repository and upload this folder. `.gitignore` keeps your key file out.
2. Go to share.streamlit.io, sign in with GitHub, click **Create app**, pick the repository and `app.py`.
3. In the app's **Settings → Secrets**, add:
   `GOOGLE_PLACES_API_KEY = "your key"`
   Leave this out if you only want visitors to browse the saved markets.
4. Click **Deploy**. You get a public link to share.

Anyone with the link can run searches on your key if you add it. Keep a budget alert on in Google Cloud, or deploy without the key so visitors only see saved markets.
