# DAX measures

The report has 26 measures, all in the `_Measures` table and grouped here by display folder. Each one also has a description in the model, which Power BI Desktop shows when you hover over it in the Data pane, and its own `.dax` file under [DAX](DAX).

Last updated: 23 December 2026

## Before you use them

- **Most measures need one country, one indicator and one year.** They return blank otherwise, because adding different indicators, countries or years together would mean nothing.
- **World Bank groups sit in the same table as countries.** Pages that summarise countries need the filter `IsAggregate = False`. The Country Profile page uses `Profile Type` instead, so that readers can choose a region.
- **Blank means no data, not zero.**

**Standard dynamic format:** whole numbers for population and GDP per capita, and two decimal places for everything else.

## Summary

| Measure | Folder | What it shows |
|---|---|---|
| Indicator Value | Base | The value of one indicator for one country or group in one year. |
| World Value | Base | The World Bank's own figure for the world, whatever country is selected. |
| Median Value | Base | Middle value across the countries in the current selection, for one indicator and one year. |
| Observation Count | Coverage | Number of rows in the data for the current selection, with or without a value. |
| Nonmissing Observation Count | Coverage | Number of rows that have a value. |
| Missing Observation Count | Coverage | Number of rows with no value. |
| Data Coverage % | Coverage | Share of rows that have a value. |
| Economies With Data | Coverage | Number of economies with a value, for one indicator and one year. |
| Previous Year Value | Change | The indicator value one calendar year before the selected year. |
| YoY Absolute Change | Change | Change from the previous year, in the indicator's own unit. |
| YoY Percent Change | Change | Percentage change from the previous year. |
| Latest Available Year | Latest Available | Most recent year with a value, up to the latest year selected. |
| Latest Available Value | Latest Available | Indicator value for the latest available year. |
| Indicator Title | Comparison | Chart title made from the selected indicator's name and unit. |
| Indicator Note | Comparison | Definition and analytical note for the selected indicator. |
| Global Rank | Comparison | Position among all economies with a value, where 1 is the highest value. |
| GDP per capita | Wellbeing | GDP per person, adjusted for price differences between countries (PPP, constant 2021 international dollars). |
| Life Expectancy | Wellbeing | Life expectancy at birth, in years. |
| Population | Wellbeing | Total population. |
| Expected Life Expectancy | Wellbeing | Life expectancy that would be typical for a country's income in the selected year. |
| Years vs Expected | Wellbeing | Actual life expectancy minus the life expectancy expected at that income. |
| Variation Explained | Wellbeing | Share of the variation in life expectancy between economies that is linked to income (R squared). |
| Region Latest | Profile | The World Bank figure for the selected country's region, for the same year as the country's latest value. |
| World Latest | Profile | The World Bank figure for the world, for the same year as the selected country's or region's latest value. |
| Region Trend | Profile | The World Bank figure for the selected country's region, year by year. |
| Profile Title | Profile | Table title made from the selected country or region. |

## Base

The values everything else builds on.

### Indicator Value

The value of one indicator for one country or group in one year. Blank unless exactly one of each is in context, so different indicators, countries or years are never added together. Most other measures build on this one.

- **Format:** Standard dynamic format
- **Builds on:** No other measures
- **Used on:** Global overview, Country Comparison and Country Profile.

```dax
Indicator Value =
IF
(
    HASONEVALUE(DimIndicator[IndicatorCode])
        && HASONEVALUE(DimCountry[CountryCode])
        && HASONEVALUE(DimYear[Year]),
    sum(FactIndicators[Value])
)
```

### World Value

The World Bank's own figure for the world, whatever country is selected. Reads the World entry (WLD) and does not add or average countries. Blank where the World Bank publishes no world figure, such as the Gini index.

- **Format:** Dynamic. Population in billions, GDP per capita as a whole number, GDP growth with a % sign, everything else to one decimal place
- **Builds on:** Indicator Value
- **Used on:** Global overview and Country Profile.

```dax
World Value =
CALCULATE
    (
        [Indicator Value],
        REMOVEFILTERS(DimCountry),
        DimCountry[CountryCode] = "WLD"
    )
```

### Median Value

Middle value across the countries in the current selection, for one indicator and one year. Every country counts equally, whatever its population. Filter out World Bank groups on the page, or they are included.

- **Format:** Standard dynamic format
- **Builds on:** Indicator Value
- **Used on:** Global overview, median by region chart.

```dax
Median Value =
IF (
    HASONEVALUE ( DimIndicator[IndicatorCode] ) && HASONEVALUE ( DimYear[Year] ),
    MEDIANX ( VALUES ( DimCountry[CountryCode] ), [Indicator Value] )
)
```

## Coverage

How complete the data is.

### Observation Count

Number of rows in the data for the current selection, with or without a value. One row is one economy or group, one indicator and one year. World Bank groups are counted unless they are filtered out.

- **Format:** `#,0`
- **Builds on:** No other measures
- **Used on:** Not on a page yet. Kept for the planned data quality page.

```dax
Observation Count =
COUNTROWS(FactIndicators)
```

### Nonmissing Observation Count

Number of rows that have a value. A value of zero counts as data. World Bank groups are counted unless they are filtered out.

- **Format:** `#,0`
- **Builds on:** No other measures
- **Used on:** Global overview, through Economies With Data.

```dax
Nonmissing Observation Count =
COUNT(FactIndicators[Value])
```

### Missing Observation Count

Number of rows with no value. All rows minus the rows with a value.

- **Format:** `#,0`
- **Builds on:** Observation Count, Nonmissing Observation Count
- **Used on:** Not on a page yet. Kept for the planned data quality page.

```dax
Missing Observation Count =
[Observation Count] - [Nonmissing Observation Count]
```

### Data Coverage %

Share of rows that have a value. Rows with a value divided by all rows. DIVIDE returns blank instead of an error when there are no rows.

- **Format:** `0.0%;-0.0%;0.0%`
- **Builds on:** Observation Count, Nonmissing Observation Count
- **Used on:** Not on a page yet. Kept for the planned data quality page.

```dax
Data Coverage % =
DIVIDE([Nonmissing Observation Count], [Observation Count])
```

### Economies With Data

Number of economies with a value, for one indicator and one year. Shows how many economies sit behind a median. Filter out World Bank groups on the page, or they are counted.

- **Format:** `0`
- **Builds on:** Nonmissing Observation Count
- **Used on:** Global overview, median by region chart.

```dax
Economies With Data =
IF (
    HASONEVALUE ( DimIndicator[IndicatorCode] ) && HASONEVALUE ( DimYear[Year] ),
    [Nonmissing Observation Count]
)
```

## Change

Movement from one year to the next.

### Previous Year Value

The indicator value one calendar year before the selected year. Blank if more than one year is selected or the earlier year has no value.

- **Format:** `#,0.00`
- **Builds on:** Indicator Value
- **Used on:** Country Comparison, through the two year on year measures.

```dax
Previous Year Value =
VAR Y =
    SELECTEDVALUE ( DimYear[Year] )
RETURN
    IF (
        NOT ISBLANK ( Y ),
        CALCULATE (
            [Indicator Value],
            REMOVEFILTERS ( DimYear ),
            DimYear[Year] = Y - 1
        )
    )
```

### YoY Absolute Change

Change from the previous year, in the indicator's own unit. For indicators that are already percentages, read the result as percentage points. Blank if either year is missing.

- **Format:** Standard dynamic format
- **Builds on:** Indicator Value, Previous Year Value
- **Used on:** Country Comparison table.

```dax
YoY Absolute Change =
VAR CurrentValue = [Indicator Value]
VAR PreviousValue = [Previous Year Value]
RETURN
    IF (
        NOT ISBLANK ( CurrentValue ) && NOT ISBLANK ( PreviousValue ),
        CurrentValue - PreviousValue
    )
```

### YoY Percent Change

Percentage change from the previous year. Calculated only for GDP per capita, population, under-five mortality and CO2 per capita. Blank for the other indicators, and when the previous value is missing or zero.

- **Format:** `0.00%;-0.00%;0.00%`
- **Builds on:** Previous Year Value, YoY Absolute Change
- **Used on:** Country Comparison table.

```dax
YoY Percent Change =
VAR PreviousValue = [Previous Year Value]
VAR IsLevel =
    SELECTEDVALUE ( DimIndicator[IndicatorCode] )
        IN { "NY.GDP.PCAP.PP.KD", "SP.POP.TOTL", "SH.DYN.MORT", "EN.GHG.CO2.PC.CE.AR5" }
RETURN
    IF (
        IsLevel && NOT ISBLANK ( PreviousValue ) && PreviousValue <> 0,
        DIVIDE ( [YoY Absolute Change], ABS ( PreviousValue ) )
    )
```

## Latest Available

The most recent figure, because indicators finish in different years.

### Latest Available Year

Most recent year with a value, up to the latest year selected. Needs one country or group and one indicator. With no year selected, it searches the whole period.

- **Format:** `0`
- **Builds on:** No other measures
- **Used on:** Country Comparison and Country Profile.

```dax
Latest Available Year =
VAR MaxYear = MAX(DimYear[Year])
RETURN
IF(
    HASONEVALUE(DimIndicator[IndicatorCode]) && HASONEVALUE(DimCountry[CountryCode]),
    CALCULATE(
        MAX(FactIndicators[Year]),
        REMOVEFILTERS(DimYear),
        DimYear[Year] <= MaxYear,
        NOT ISBLANK(FactIndicators[Value])
    )
)
```

### Latest Available Value

Indicator value for the latest available year. Years can differ between indicators and countries, so show Latest Available Year beside it.

- **Format:** Standard dynamic format
- **Builds on:** Indicator Value, Latest Available Year
- **Used on:** Country Comparison and Country Profile.

```dax
Latest Available Value =
VAR LatestYear = [Latest Available Year]
RETURN
IF(
    NOT ISBLANK(LatestYear),
    CALCULATE(
        [Indicator Value],
        REMOVEFILTERS(DimYear),
        DimYear[Year] = LatestYear
    )
)
```

## Comparison

Titles, notes and ranking for comparing countries.

### Indicator Title

Chart title made from the selected indicator's name and unit. Asks the reader to select one indicator if none, or more than one, is selected.

- **Format:** Text
- **Builds on:** No other measures
- **Used on:** Chart titles on Country Comparison and Country Profile.

```dax
Indicator Title =
VAR IndicatorName = SELECTEDVALUE(DimIndicator[ShortName])
RETURN
IF(
    ISBLANK(IndicatorName),
    "Select one indicator",
    IndicatorName & " (" & SELECTEDVALUE(DimIndicator[Unit]) & ")"
)
```

### Indicator Note

Definition and analytical note for the selected indicator. Blank unless exactly one indicator is selected. The text comes from the DimIndicator table.

- **Format:** Text
- **Builds on:** No other measures
- **Used on:** Country Comparison note card.

```dax
Indicator Note =
IF(
    HASONEVALUE(DimIndicator[IndicatorCode]),
    SELECTEDVALUE(DimIndicator[Definition]) & ". " & SELECTEDVALUE(DimIndicator[AnalyticalNote]) & "."
)
```

### Global Rank

Position among all economies with a value, where 1 is the highest value. Highest is not always best: for under-five mortality, rank 1 is the highest death rate. Region and country slicers do not change the rank. Ties share a rank and the next rank is skipped.

- **Format:** `0`
- **Builds on:** Indicator Value
- **Used on:** Country Comparison table.

```dax
Global Rank =
VAR CurrentValue = [Indicator Value]
VAR Economies =
    FILTER(
        ALL(DimCountry),
        NOT DimCountry[IsAggregate] && NOT ISBLANK([Indicator Value])
    )
RETURN
IF(
    NOT ISBLANK(CurrentValue),
    RANKX(Economies, [Indicator Value], CurrentValue, DESC, Skip)
)
```

## Wellbeing

The link between income and life expectancy.

### GDP per capita

GDP per person, adjusted for price differences between countries (PPP, constant 2021 international dollars). Fixed to one indicator, so it works without an indicator slicer. Needs one country and one year.

- **Format:** `#,0`
- **Builds on:** Indicator Value
- **Used on:** Growth versus Wellbeing.

```dax
GDP per capita =
CALCULATE([Indicator Value], DimIndicator[IndicatorCode] = "NY.GDP.PCAP.PP.KD")
```

### Life Expectancy

Life expectancy at birth, in years. Fixed to one indicator, so it works without an indicator slicer. The data ends in 2024.

- **Format:** `0.0`
- **Builds on:** Indicator Value
- **Used on:** Growth versus Wellbeing.

```dax
Life Expectancy =
CALCULATE
    (
        [Indicator Value], DimIndicator[IndicatorCode] = "SP.DYN.LE00.IN")
```

### Population

Total population. Fixed to one indicator, so it works without an indicator slicer. Sets the bubble size on the scatter chart.

- **Format:** `#,0`
- **Builds on:** Indicator Value
- **Used on:** Growth versus Wellbeing.

```dax
Population =
CALCULATE
    (
        [Indicator Value], DimIndicator[IndicatorCode] =
        "SP.POP.TOTL"
    )
```

### Expected Life Expectancy

Life expectancy that would be typical for a country's income in the selected year. Fits a straight line between life expectancy and the natural log of GDP per capita across all economies with both values, then reads off the country's point. Slicers for region, income group and country do not change the line. This shows an association, not a cause.

- **Format:** `0.0`
- **Builds on:** GDP per capita, Life Expectancy
- **Used on:** Growth versus Wellbeing, through Years vs Expected.

```dax
Expected Life Expectancy =
VAR CountryGDP = [GDP per Capita]
VAR Points =
    FILTER(
        ADDCOLUMNS(
            FILTER(ALL(DimCountry), NOT DimCountry[IsAggregate]),
            "@X", [GDP per Capita],
            "@Y", [Life Expectancy]
        ),
        [@X] > 0 && NOT ISBLANK([@Y])
    )
VAR Fit = LINESTX(Points, [@Y], LN([@X]))
RETURN
IF(
    CountryGDP > 0 && COUNTROWS(Points) > 2,
    MAXX(Fit, [Intercept] + [Slope1] * LN(CountryGDP))
)
```

### Years vs Expected

Actual life expectancy minus the life expectancy expected at that income. Positive means people live longer than income alone would suggest; negative means shorter. Blank if either figure is missing.

- **Format:** `0.0`
- **Builds on:** Life Expectancy, Expected Life Expectancy
- **Used on:** Growth versus Wellbeing.

```dax
Years vs Expected =
VAR Actual = [Life Expectancy]
VAR Expected = [Expected Life Expectancy]
RETURN
IF(NOT ISBLANK(Actual) && NOT ISBLANK(Expected), Actual - Expected)
```

### Variation Explained

Share of the variation in life expectancy between economies that is linked to income (R squared). Uses the same line as Expected Life Expectancy and always covers all economies. Needs one year. This shows an association, not a cause.

- **Format:** `0%;-0%;0%`
- **Builds on:** GDP per capita, Life Expectancy
- **Used on:** Growth versus Wellbeing card.

```dax
Variation Explained =
VAR Points =
    FILTER(
        ADDCOLUMNS(
            FILTER(ALL(DimCountry), NOT DimCountry[IsAggregate]),
            "@X", [GDP per Capita],
            "@Y", [Life Expectancy]
        ),
        [@X] > 0 && NOT ISBLANK([@Y])
    )
RETURN
IF(
    HASONEVALUE(DimYear[Year]) && COUNTROWS(Points) > 2,
    MAXX(LINESTX(Points, [@Y], LN([@X])), [CoefficientOfDetermination])
)
```

## Profile

One country or region beside its region and the world.

### Region Latest

The World Bank figure for the selected country's region, for the same year as the country's latest value. Uses the closest earlier year if the region has no value for that year. Blank when a region is selected, and for the Gini index, which has no regional figures.

- **Format:** Standard dynamic format
- **Builds on:** Latest Available Year, Latest Available Value
- **Used on:** Country Profile table.

```dax
Region Latest =
VAR SelectedRegion = SELECTEDVALUE(DimCountry[Region])
VAR LatestYear = [Latest Available Year]
RETURN
IF(
    NOT ISBLANK(LatestYear),
    CALCULATE(
        [Latest Available Value],
        REMOVEFILTERS(DimCountry),
        DimCountry[CountryName] = SelectedRegion,
        REMOVEFILTERS(DimYear),
        DimYear[Year] = LatestYear
    )
)
```

### World Latest

The World Bank figure for the world, for the same year as the selected country's or region's latest value. Uses the closest earlier year if there is no world value for that year. Blank for the Gini index.

- **Format:** Standard dynamic format
- **Builds on:** Latest Available Year, Latest Available Value
- **Used on:** Country Profile table.

```dax
World Latest =
VAR LatestYear = [Latest Available Year]
RETURN
IF(
    NOT ISBLANK(LatestYear),
    CALCULATE(
        [Latest Available Value],
        REMOVEFILTERS(DimCountry),
        DimCountry[CountryCode] = "WLD",
        REMOVEFILTERS(DimYear),
        DimYear[Year] = LatestYear
    )
)
```

### Region Trend

The World Bank figure for the selected country's region, year by year. Blank when a region is selected, because a region does not belong to another region.

- **Format:** Standard dynamic format
- **Builds on:** Indicator Value
- **Used on:** Country Profile line chart.

```dax
Region Trend =
VAR SelectedRegion = SELECTEDVALUE(DimCountry[Region])
RETURN
CALCULATE(
    [Indicator Value],
    REMOVEFILTERS(DimCountry),
    DimCountry[CountryName] = SelectedRegion)
```

### Profile Title

Table title made from the selected country or region. Asks the reader to select one if none, or more than one, is selected.

- **Format:** Text
- **Builds on:** No other measures
- **Used on:** Country Profile table title.

```dax
Profile Title =
SELECTEDVALUE(DimCountry[CountryName], "Select one country or region") & " at a glance"
```
