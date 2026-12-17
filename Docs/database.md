# Database Documentation: Fleet, Routes, and Package Management

## 1. Business Rules

### Cardinality and Participation Rules
* **RN-01 (Schedule assignment):** A driver can have multiple assigned schedules (`1:N`), but every schedule must belong to a single driver (total participation of the weak entity `Schedule`).
* **RN-02 (Route stops / visited locations):** A schedule can visit multiple locations (`N:N`), and each location can be part of multiple schedules. Every stop in a schedule's route must define a sequential order (`stop_order`).
* **RN-03 (Vehicle operation):** A driver can be assigned several vehicles (`1:N`), but each vehicle is operated by a single driver.
* **RN-04 (Vehicle classification):** Every vehicle belongs to a single vehicle type (`N:1`), and a vehicle type can group multiple vehicles.
* **RN-05 (Package delivery assignment):** A schedule can deliver multiple packages (`1:N`), and each package is assigned to a single schedule for delivery.
* **RN-06 (Package origin and destination):** Every package must originate from a single valid location (`sale` / `N:1`) and arrive at a single valid location (`llega` / `N:1`).

### Integrity and Domain Rules
* **RN-07 (Shift identification):** A schedule is uniquely identified by combining the driver's identification (`id_number`), `date`, and `start_time`, allowing a driver to have more than one shift on the same day without collisions.
* **RN-08 (Temporal consistency):** In every schedule record, `end_time` must be strictly later than `start_time` (`end_time > start_time`).
* **RN-09 (Controlled location catalog):** Free-text location entries are not allowed; any city recorded in a route stop or as a package origin/destination must already exist in the `Location` table.
* **RN-10 (Unique stop sequence):** Within the same schedule, no two stops can share the same `stop_order` value (`UNIQUE` on schedule key + `stop_order`), and `stop_order` must be a positive integer (`>= 1`).
* **RN-11 (Distinct origin and destination):** For intercity shipments, a package's `origin_city` must be different from its `destination_city` (`origin_city <> destination_city`).
* **RN-12 (Positive physical values):** The attributes `fuel_capacity`, `max_capacity`, `weight` (both vehicle and package), `alpha`, and `beta` must be numeric values greater than zero (`> 0`).

---

## 2. Data Dictionary

### Table: `Driver`
Stores basic identification information for authorized drivers.

| Attribute | Data Type (SQL) | Constraints | Nullability | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id_number` | `VARCHAR(20)` | `PK` | `NOT NULL` | Unique identity document number of the driver. |
| `first_name` | `VARCHAR(50)` | — | `NOT NULL` | Driver's first given name. |
| `middle_name` | `VARCHAR(50)` | — | `NULL` | Driver's middle name (optional). |
| `last_name` | `VARCHAR(50)` | — | `NOT NULL` | Driver's primary last name. |
| `second_last_name` | `VARCHAR(50)` | — | `NULL` | Driver's second last name (optional). |

### Table: `Location`
Master catalog of valid cities used for route stops and package origin/destination tracking.

| Attribute | Data Type (SQL) | Constraints | Nullability | Description |
| :--- | :--- | :--- | :--- | :--- |
| `city` | `VARCHAR(100)` | `PK` | `NOT NULL` | Official and unique name of the city or hub (`RN-09`). |

### Table: `Schedule` (Weak Entity)
Records scheduled shifts per driver.

| Attribute | Data Type (SQL) | Constraints | Nullability | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id_number` | `VARCHAR(20)` | `PK`, `FK` -> `Driver` | `NOT NULL` | Identification of the driver owning the schedule (`RN-01`). |
| `date` | `DATE` | `PK` (partial) | `NOT NULL` | Scheduled date for the shift (`RN-07`). |
| `start_time` | `TIME` | `PK` (partial) | `NOT NULL` | Shift start time (`RN-07`). |
| `end_time` | `TIME` | `CHECK (> start_time)` | `NOT NULL` | Shift end time (`RN-08`). |
| `active` | `BOOLEAN` | — | `NOT NULL` | Indicates if the schedule is active (`RN-09`). |

### Table: `Schedule_Route` (Associative Table from `visita` `N:N`)
Defines the ordered sequence of locations (route) that a schedule must visit.

| Attribute | Data Type (SQL) | Constraints | Nullability | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id_number` | `VARCHAR(20)` | `PK`, `FK` -> `Schedule` | `NOT NULL` | Driver ID component of the schedule key (`RN-02`). |
| `date` | `DATE` | `PK`, `FK` -> `Schedule` | `NOT NULL` | Date component of the schedule key (`RN-02`). |
| `start_time` | `TIME` | `PK`, `FK` -> `Schedule` | `NOT NULL` | Start time component of the schedule key (`RN-02`). |
| `city` | `VARCHAR(100)` | `PK`, `FK` -> `Location` | `NOT NULL` | City visited in this route stop (`RN-02`, `RN-09`). |
| `stop_order` | `INT` | `UNIQUE` (with schedule key), `CHECK (>= 1)` | `NOT NULL` | Sequential position of the location in the route (`RN-10`). |

### Table: `Package`
Tracks individual packages, their physical weight, dispatch time, origin, destination, and assigned delivery schedule.

| Attribute | Data Type (SQL) | Constraints | Nullability | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(30)` | `PK` | `NOT NULL` | Unique identifier of the package. |
| `departure_time` | `TIME` | — | `NOT NULL` | Scheduled or actual departure time of the package. |
| `weight` | `DECIMAL(10,2)` | `CHECK (> 0)` | `NOT NULL` | Weight of the package (`RN-12`). |
| `origin_city` | `VARCHAR(100)` | `FK` -> `Location` | `NOT NULL` | City where the package departs from (`RN-06`, `RN-09`). |
| `destination_city` | `VARCHAR(100)` | `FK` -> `Location`, `CHECK (<> origin_city)` | `NOT NULL` | City where the package arrives (`RN-06`, `RN-09`, `RN-11`). |
| `id_number` | `VARCHAR(20)` | `FK` -> `Schedule` (composite) | `NULL` | Driver ID component of the assigned schedule key (`RN-05`). |
| `date` | `DATE` | `FK` -> `Schedule` (composite) | `NULL` | Date component of the assigned schedule key (`RN-05`). |
| `start_time` | `TIME` | `FK` -> `Schedule` (composite) | `NULL` | Start-time component of the assigned schedule key (`RN-05`). |

### Table: `Vehicle_Type`
Technical catalog defining operational characteristics and physical parameters by vehicle category.

| Attribute | Data Type (SQL) | Constraints | Nullability | Description |
| :--- | :--- | :--- | :--- | :--- |
| `type` | `VARCHAR(50)` | `PK` | `NOT NULL` | Unique name or code of the vehicle category. |
| `max_capacity` | `DECIMAL(10,2)` | `CHECK (> 0)` | `NOT NULL` | Maximum allowed load or passenger capacity (`RN-12`). |
| `weight` | `DECIMAL(10,2)` | `CHECK (> 0)` | `NOT NULL` | Nominal weight or curb weight of the vehicle type (`RN-12`). |
| `alpha` | `DECIMAL(8,4)` | `CHECK (> 0)` | `NOT NULL` | Technical/operational parameter alpha of the model (`RN-12`). |
| `beta` | `DECIMAL(8,4)` | `CHECK (> 0)` | `NOT NULL` | Technical/operational parameter beta of the model (`RN-12`). |

### Table: `Vehicle`
Inventory of active vehicles associated with a type and assigned to a driver.

| Attribute | Data Type (SQL) | Constraints | Nullability | Description |
| :--- | :--- | :--- | :--- | :--- |
| `license_plate` | `VARCHAR(10)` | `PK` | `NOT NULL` | Unique vehicle registration plate. |
| `fuel_capacity` | `DECIMAL(8,2)` | `CHECK (> 0)` | `NOT NULL` | Maximum fuel tank capacity (`RN-12`). |
| `id_number` | `VARCHAR(20)` | `FK` -> `Driver` | `NOT NULL` | Responsible driver assigned to the vehicle (`RN-03`). |
| `type` | `VARCHAR(50)` | `FK` -> `Vehicle_Type` | `NOT NULL` | Technical category to which the vehicle belongs (`RN-04`). |
## 4. Entity-Relationship Diagram (ERD)
The following diagram illustrates the relationships between the entities in the fleet and schedule management system:
![ERD Diagram](img/erd_diagram.png)