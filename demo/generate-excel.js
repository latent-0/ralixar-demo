#!/usr/bin/env node
import XLSX from 'xlsx'
import fs from 'fs'
import path from 'path'
import { fileURLToPath } from 'url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

// Shipment data
const shipmentsData = [
  { 'Shipment ID': 'SHP-IN-2026-00841', 'Origin Port': 'SGSIN', 'Destination Port': 'INNSA', 'Vessel': 'MSC Gulsun', 'ETA': '2026-08-23', 'Status': 'In Transit', 'Dwell Hours': 82, 'Events': 4, 'Delay Risk': 'Medium', 'Notes': 'Transshipment completed' },
  { 'Shipment ID': 'SHP-IN-2026-00842', 'Origin Port': 'HKHKG', 'Destination Port': 'INMAA', 'Vessel': 'Maersk Seatrade', 'ETA': '2026-08-26', 'Status': 'In Transit', 'Dwell Hours': 114, 'Events': 3, 'Delay Risk': 'High', 'Notes': 'Port congestion forecast' },
  { 'Shipment ID': 'SHP-IN-2026-00843', 'Origin Port': 'AUSSY', 'Destination Port': 'INMAA1', 'Vessel': 'CMA CGM Antoine', 'ETA': '2026-08-25', 'Status': 'In Transit', 'Dwell Hours': 96, 'Events': 2, 'Delay Risk': 'Low', 'Notes': 'On schedule' },
  { 'Shipment ID': 'SHP-IN-2026-00844', 'Origin Port': 'CHSHA', 'Destination Port': 'JNINSA', 'Vessel': 'ONE Innovation', 'ETA': '2026-08-28', 'Status': 'In Port', 'Dwell Hours': 45, 'Events': 5, 'Delay Risk': 'Very High', 'Notes': 'Awaiting release' },
  { 'Shipment ID': 'SHP-IN-2026-00845', 'Origin Port': 'ROTRDM', 'Destination Port': 'INMAA2', 'Vessel': 'Evergreen Ever Given', 'ETA': '2026-08-24', 'Status': 'In Transit', 'Dwell Hours': 68, 'Events': 1, 'Delay Risk': 'Low', 'Notes': 'Direct route' },
]

// Routes data
const routesData = [
  { 'Route ID': 'ROUTE-001', 'Origin': 'Pune Plant', 'Destination': 'Mundra Port', 'Mode': 'Road + Ocean', 'Cost INR': 43000, 'Duration Hours': 52, 'Reliability %': 92, 'Vehicle Capacity': 10, 'Available Slots': 2, 'Dwell Estimate': 18, 'Network Status': 'Clear', 'Recommended': 'Yes' },
  { 'Route ID': 'ROUTE-002', 'Origin': 'Pune Plant', 'Destination': 'Mundra Port', 'Mode': 'Rail + Ocean', 'Cost INR': 35000, 'Duration Hours': 70, 'Reliability %': 80, 'Vehicle Capacity': 15, 'Available Slots': 0, 'Dwell Estimate': 24, 'Network Status': 'Disruption', 'Recommended': 'No' },
  { 'Route ID': 'ROUTE-003', 'Origin': 'Pune Plant', 'Destination': 'Nhava Sheva', 'Mode': 'Road + Ocean', 'Cost INR': 41500, 'Duration Hours': 48, 'Reliability %': 94, 'Vehicle Capacity': 10, 'Available Slots': 3, 'Dwell Estimate': 16, 'Network Status': 'Clear', 'Recommended': 'No' },
  { 'Route ID': 'ROUTE-004', 'Origin': 'Pune Plant', 'Destination': 'Nhava Sheva', 'Mode': 'Rail + Ocean', 'Cost INR': 33500, 'Duration Hours': 68, 'Reliability %': 78, 'Vehicle Capacity': 15, 'Available Slots': 1, 'Dwell Estimate': 22, 'Network Status': 'Disruption', 'Recommended': 'No' },
  { 'Route ID': 'ROUTE-005', 'Origin': 'Delhi Hub', 'Destination': 'Chennai Port', 'Mode': 'Road + Air + Ocean', 'Cost INR': 52000, 'Duration Hours': 36, 'Reliability %': 96, 'Vehicle Capacity': 8, 'Available Slots': 4, 'Dwell Estimate': 12, 'Network Status': 'Clear', 'Recommended': 'Yes' },
]

function createExcelFiles() {
  try {
    // Create shipments workbook
    const shipmentsWb = XLSX.utils.book_new()
    const shipmentsWs = XLSX.utils.json_to_sheet(shipmentsData)
    XLSX.utils.book_append_sheet(shipmentsWb, shipmentsWs, 'Shipments')
    XLSX.writeFile(shipmentsWb, path.join(__dirname, 'demo-shipments.xlsx'))
    console.log('✓ Created demo-shipments.xlsx')

    // Create routes workbook
    const routesWb = XLSX.utils.book_new()
    const routesWs = XLSX.utils.json_to_sheet(routesData)
    XLSX.utils.book_append_sheet(routesWb, routesWs, 'Routes')
    XLSX.writeFile(routesWb, path.join(__dirname, 'demo-routes.xlsx'))
    console.log('✓ Created demo-routes.xlsx')

    // Create combined workbook with both sheets
    const combinedWb = XLSX.utils.book_new()
    XLSX.utils.book_append_sheet(combinedWb, shipmentsWs, 'Shipments')
    XLSX.utils.book_append_sheet(combinedWb, routesWs, 'Routes')
    XLSX.writeFile(combinedWb, path.join(__dirname, 'demo-operations.xlsx'))
    console.log('✓ Created demo-operations.xlsx')

    console.log('\n📊 Demo files ready in /demo folder')
  } catch (error) {
    console.error('Error creating Excel files:', error.message)
  }
}

createExcelFiles()
