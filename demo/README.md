# Demo Data Files for Ralixar Operations Dashboard

Test the CSV/Excel ingestion feature with these realistic sample datasets.

## Available Demo Files

### Excel Files (recommended)
- **demo-shipments.xlsx** – Shipment tracking data with ETA, dwell hours, delay risk, vessel info
- **demo-routes.xlsx** – Route planning data with cost, duration, reliability, vehicle capacity
- **demo-operations.xlsx** – Combined workbook with both Shipments and Routes sheets

### CSV Files (alternative)
- **shipments.csv** – Shipment tracking in CSV format
- **routes.csv** – Route planning in CSV format

## How to Use

1. **Upload to the Dashboard**
   - Open the Ralixar Operations Dashboard
   - Go to **Planning · E10** tab for routes, or **Tracking · E12** for shipments
   - Click the upload box and select any demo file (`.xlsx`, `.csv`)
   - The app will parse and display the data preview

2. **Generate AI Recommendations**
   - After uploading, click **🤖 Generate AI recommendations from uploaded data**
   - Groq AI will analyze your data and suggest optimal routes/alerts based on operational constraints

3. **Test Different Scenarios**
   - Use **demo-shipments.xlsx** to test tracking predictions
   - Use **demo-routes.xlsx** to test route optimization with multiple carrier options
   - Use **demo-operations.xlsx** for a full operational scenario

## Data Schema

### Shipments Data
```
Shipment ID, Origin Port, Destination Port, Vessel, ETA, Status, Dwell Hours, Events, Delay Risk, Notes
```

### Routes Data
```
Route ID, Origin, Destination, Mode, Cost INR, Duration Hours, Reliability %, Vehicle Capacity, Available Slots, Dwell Estimate, Network Status, Recommended
```

## Generating New Demo Files

To regenerate the Excel files (or add more data):

```bash
node generate-excel.js
```

Edit the `generate-excel.js` file to modify the sample data before regenerating.

---

**Tip:** The AI recommendations will vary based on your Groq API configuration and model selection. Upload the same file multiple times to see how the AI adapts to different operational constraints (e.g., rail closures, congestion levels).
