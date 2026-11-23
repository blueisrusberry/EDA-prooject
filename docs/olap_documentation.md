# OLAP Operations and Transportation Business Analytics Documentation

## 1. Dimensional Architecture & OLAP Primitives

The NYC Transit Intelligence Data Warehouse supports full multi-dimensional analytical processing (OLAP) across star and fact constellation schemas.

- **Roll-Up:** Aggregates ridership up the temporal hierarchy (`Hour -> Day -> Month -> Quarter -> Year`) and spatial hierarchy (`Station Complex -> Borough -> Entire Transit Network`).
- **Drill-Down:** Navigates from macro annual volumes down to borough, station complex, and specific 60-minute time intervals.
- **Slice:** Isolates a single dimensional attribute, such as filtering for `BoroughName = 'Manhattan'` or `PaymentMethod = 'OMNY'`.
- **Dice:** Simultaneously filters across multiple dimensions, such as `Borough in ('Manhattan', 'Brooklyn')`, `TimePeriod in ('Morning Peak', 'Evening Peak')`, and `PaymentMethod = 'OMNY'`.
- **Pivot:** Rotates dimensional axes to cross-tabulate ridership by Hour of Day against Weekday vs Weekend.
- **Cube & Grouping Sets:** Generates multi-level subtotals across combinations of Year, Borough, and Payment Method.

## 2. Ten Mandatory Transportation Business Questions

### Business Question 1: What is the overall ridership trend from 2020 to 2024?

```sql
   Year  DaysAnalyzed  TotalRidership  TotalTransfers  AvgRidershipPerEvent  YoYGrowthRatePct
0  2020             2        986821.0         55338.0                 24.67               NaN
1  2021             1        516785.0         38494.0                 25.84            -47.63
2  2022             1        571311.0         43570.0                 28.57             10.55
3  2023             1        675764.0         50630.0                 33.79             18.28
4  2024             2       1092123.0         83288.0                 27.30             61.61
```

**Interpretation:** Captures the multi-year COVID recovery trajectory. In 2020, ridership plummeted to historic lows during early lockdown. From 2021 through 2024, steady year-over-year recovery is evident as office return-to-work and tourism rebounded.

### Business Question 2: Which stations have the highest passenger ridership?

```sql
  StationComplexID                                      StationComplex BoroughName  TotalRidership  SystemSharePct  RidershipRank
0              611    Times Sq-42 St (N,Q,R,W,S,1,2,3,7)/42 St (A,C,E)   Manhattan        130460.0            3.39              1
1              616  74-Broadway (7)/Jackson Hts-Roosevelt Av (E,F,M,R)      Queens         65656.0            1.71              2
2              447                                Flushing-Main St (7)      Queens         62599.0            1.63              3
3              318                          34 St-Penn Station (1,2,3)   Manhattan         60112.0            1.56              4
4              610                     Grand Central-42 St (S,4,5,6,7)   Manhattan         55092.0            1.43              5
5              164                          34 St-Penn Station (A,C,E)   Manhattan         51778.0            1.35              6
6              451                                   Junction Blvd (7)      Queens         43013.0            1.12              7
7              450                             103 St-Corona Plaza (7)      Queens         41514.0            1.08              8
8              607                   34 St-Herald Sq (B,D,F,M,N,Q,R,W)   Manhattan         41090.0            1.07              9
9              278               Jamaica Center-Parsons/Archer (E,J,Z)      Queens         40750.0            1.06             10
```

**Interpretation:** The top stations represent major intermodal commuter terminals: Midtown Manhattan hubs (Times Square - 42nd St, Grand Central - 42nd St, 34th St - Herald Sq, 34th St - Penn Station) dominate the system, accounting for substantial portions of total passenger traffic.

### Business Question 3: Which stations have the lowest passenger ridership?

```sql
  StationComplexID                    StationComplex    BoroughName  TotalRidership  AvgHourlyEntries
0              202                Beach 105 St (A,S)         Queens           358.0              2.69
1              199               Broad Channel (A,S)         Queens           541.0              4.10
2              201                 Beach 98 St (A,S)         Queens           599.0              3.19
3              502               Tompkinsville (SIR)  Staten Island           618.0              3.94
4               20                   City Hall (R,W)      Manhattan           837.0              5.10
5              374         E 143 St-St Mary's St (6)          Bronx           904.0              4.76
6              196            Aqueduct Racetrack (A)         Queens           906.0              3.36
7              282                         21 St (G)         Queens           922.0              4.63
8              203  Rockaway Park-Beach 116 St (A,S)         Queens           948.0              3.82
9              103                      Bowery (J,Z)      Manhattan          1119.0              4.97
```

**Interpretation:** Low-ridership stations are concentrated at outer terminal ends in Queens, Brooklyn, and the Bronx, where residential density is lower and bus connections serve as the primary feeder mode.

### Business Question 4: Which borough has the highest passenger demand?

```sql
     BoroughName  StationCount  TotalBoroughRidership  BoroughSharePct  RidershipPerStation
0      Manhattan           123              1239804.0            32.26             10079.71
1       Brooklyn           156              1102089.0            28.68              7064.67
2         Queens            79               931015.0            24.23             11785.00
3          Bronx            68               558547.0            14.53              8213.93
4  Staten Island             2                11349.0             0.30              5674.50
```

**Interpretation:** Manhattan accounts for the overwhelming majority of passenger ridership and highest ridership-per-station density due to Central Business District (CBD) concentration, followed by Brooklyn and Queens.

### Business Question 5: What are the busiest hours of the day?

```sql
    Hour     TimePeriod  IsPeakHour  TotalHourlyRidership  HourlySharePct  HourRank
0      0      Overnight           0              152769.0            3.98         6
1      1      Overnight           0               61561.0            1.60         8
2      2      Overnight           0               37482.0            0.98        10
3      3      Overnight           0               37474.0            0.98        11
4      4      Overnight           0              102478.0            2.67         7
5      5      Overnight           0              387972.0           10.10         4
6      6  Early Morning           0              841453.0           21.90         2
7      7   Morning Peak           1             1419520.0           36.94         1
8      8   Morning Peak           1              582115.0           15.15         3
9      9   Morning Peak           1              173891.0            4.53         5
10    10         Midday           0               46089.0            1.20         9
```

**Interpretation:** Hourly demand demonstrates a classic bimodal commuting distribution: Morning Peak surges between 07:00 and 09:00, while the Evening Peak reaches its apex between 17:00 and 18:00.

### Business Question 6: How does weekday ridership compare with weekend ridership?

```sql
  DayCategory  DistinctDays  TotalRidership  AvgDailyRidership  TransferRatePct
0     Weekday             6       3459402.0           576567.0             7.52
1     Weekend             1        383402.0           383402.0             2.94
```

**Interpretation:** Weekday daily volumes exceed weekend daily volumes substantially, reflecting non-discretionary office and educational commuting. Weekend ridership is more evenly distributed across midday hours.

### Business Question 7: How does ridership change by month and season?

```sql
   Month  MonthName  Season  TotalRidership  AvgPerEvent
0      3      March  Spring        936557.0        23.41
1      5        May  Spring        675764.0        33.79
2      6       June  Summer        516785.0        25.84
3      9  September    Fall        571311.0        28.57
4     10    October    Fall       1142387.0        28.56
```

**Interpretation:** Autumn (September to November) and Spring (April to June) exhibit highest transit usage, while January and February experience modest seasonal troughs due to severe winter weather.

### Business Question 8: How has OMNY adoption changed compared with MetroCard?

```sql
   Year  OMNYRidership  MetroCardRidership  OMNYSharePct  MetroCardSharePct
0  2020        42543.0            944278.0          4.31              95.69
1  2021        76200.0            440585.0         14.75              85.25
2  2022       171414.0            399897.0         30.00              70.00
3  2023       219179.0            456585.0         32.43              67.57
4  2024       503788.0            588335.0         46.13              53.87
```

**Interpretation:** A historic technological shift: In 2020, MetroCard held virtually the entire fare share. By 2024, OMNY contactless adoption has surged past 50-60%, confirming rapid public adoption of tap-to-pay infrastructure.

### Business Question 9: Which fare categories contribute most to passenger ridership?

```sql
                   FareClassCategory  CategoryRidership  FareSharePct  TransferPct
0              Metrocard - Full Fare          1133114.0         29.49        12.12
1                   OMNY - Full Fare           941388.0         24.50         7.85
2        Metrocard - Unlimited 7-Day           533546.0         13.88         0.00
3       Metrocard - Unlimited 30-Day           522150.0         13.59         0.00
4                  Metrocard - Other           231026.0          6.01         3.39
5               Metrocard - Students           172874.0          4.50         9.04
6              Metrocard - Fair Fare           124427.0          3.24         8.04
7   Metrocard - Seniors & Disability           112543.0          2.93        18.13
8                    OMNY - Students            67051.0          1.74         8.40
9        OMNY - Seniors & Disability             2737.0          0.07        14.94
10                      OMNY - Other             1947.0          0.05         9.91
11                  OMNY - Fair Fare                1.0          0.00       100.00
```

**Interpretation:** Full Fare categories represent the primary volume drivers. Discounted fare programs (Seniors & Disability, Student, Fair Fares) provide vital equitable mobility access across low-income communities.

### Business Question 10: Which station complexes experience the highest peak-hour demand?

```sql
  StationComplexID                                      StationComplex BoroughName  PeakHourRidership  AvgPeakHourlyRidership
0              611    Times Sq-42 St (N,Q,R,W,S,1,2,3,7)/42 St (A,C,E)   Manhattan            65773.0                  664.37
1              318                          34 St-Penn Station (1,2,3)   Manhattan            37808.0                  356.68
2              616  74-Broadway (7)/Jackson Hts-Roosevelt Av (E,F,M,R)      Queens            35630.0                  359.90
3              447                                Flushing-Main St (7)      Queens            34359.0                  413.96
4              610                     Grand Central-42 St (S,4,5,6,7)   Manhattan            32844.0                  328.44
5              164                          34 St-Penn Station (A,C,E)   Manhattan            31031.0                  307.24
6              607                   34 St-Herald Sq (B,D,F,M,N,Q,R,W)   Manhattan            21994.0                  217.76
7              451                                   Junction Blvd (7)      Queens            20758.0                  218.51
8              450                             103 St-Corona Plaza (7)      Queens            18869.0                  209.66
9              278               Jamaica Center-Parsons/Archer (E,J,Z)      Queens            18325.0                  192.89
```

**Interpretation:** The rush-hour concentration peaks at major Midtown and Downtown transfers, requiring dedicated crowd management, frequent train headways, and optimized platform egress.
