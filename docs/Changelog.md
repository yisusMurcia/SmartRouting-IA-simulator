# Changelog 📃

## V2.1.0 - 2026-12-31

### Changed
- Updated package database entity to include name, description and state

### Added

- New endpoint for updating package state

## V2.0.0 - 2026-12-28
### Added
- Server for connecting to the simulator
- SQLite database for storing driver and shipment data
- API endpoints for managing drivers, vehicles, schedules, roads and packages
- Model feedback endpoint for updating the travel time prediction model
- Updated documentation for the system architecture, database model, and machine learning model

## V1.1.1 - 2026-07-16

### Fixed
- Expectimax algorithm returning inconsistent paths
### Modified
- Updated the time prediction model
- Log with more useful data

## V1.1.0 - 2026-07-15

### Added
- New constraint: Fuel consumption
- Truck data updated: Add alpha a beta values for fuel consumption calculations

### Changed
- Class rename: Driver → Truck

## V1.0.0 - 2026-07-12
First functional version