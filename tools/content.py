"""Per-collection facts quoted or summarised from the publisher's paper.

Source: Theobald, D.M., Oakleaf, J.R., Moncrieff, G., Voigt, M., Kiesecker, J.
and Kennedy, C.M. (2025). Global extent and change in human modification of
terrestrial ecosystems from 1990 to 2022. Scientific Data 12, 489.
https://doi.org/10.1038/s41597-025-04892-2 (CC BY 4.0).

* ``iucn``: the threat class number in the paper's Tables 1 and 2 (Direct
  Threats v2 / IUCN Threats Classification v3.3).
* ``threats``: each threat of the class with the data sources Tables 1 and 2
  list for it, in the tables' order.
* ``means``: Table 5, "The mean human modification values for the 2022
  cumulative threat and threat classes and 1990-2020, globally", 300 m
  columns. ``None`` where the table prints a dash ("data were not available
  for those time periods").
"""
from __future__ import annotations

YEARS = [2022, 1990, 1995, 2000, 2005, 2010, 2015, 2020]

TABLE5 = {
    "overall": [0.1120, 0.0881, 0.0899, 0.0917, 0.0937, 0.0975, 0.1004, 0.1030],
    "agriculture": [0.0671, 0.0566, 0.0569, 0.0575, 0.0581, 0.0588, 0.0597, 0.0607],
    "built-up": [0.0157, 0.0043, 0.0050, 0.0057, 0.0065, 0.0074, 0.0085, 0.0097],
    "energy-mining": [0.0015, 0.00000, 0.00000, 0.00000, 0.00000, 0.00000, 0.00001, 0.00002],
    "biological-resource-use": [0.0023, None, None, None, 0.0004, 0.0009, 0.0015, 0.0023],
    "human-accessibility": [0.0151, 0.0142, 0.0144, 0.0145, 0.0147, 0.0148, 0.0149, 0.0150],
    "natural-systems-modification": [0.0023, 0.0020, 0.0021, 0.0021, 0.0021, 0.0021, 0.0021,
                                     0.0021],
    "pollution": [0.0044, 0.0038, 0.0038, 0.0039, 0.0041, 0.0042, 0.0044, 0.0044],
    "transportation": [0.0231, 0.0178, 0.0191, 0.0200, 0.0204, 0.0230, 0.0239, 0.0241],
}

THREATS = {
    "overall": {
        "iucn": None,
        "threats": [],
    },
    "built-up": {
        "iucn": 1,
        "threats": [
            ("Housing & urban areas (1.1)",
             "Global Human Settlement Layer vR2023A (GHSL), Global Impervious Surface Area, "
             "ESA WorldCover"),
            ("Commercial & industrial areas (1.2)",
             "OSM commercial and industrial sites, World Resources Institute non-renewable "
             "power v1.3, OSM power plant polygons"),
            ("Tourism & recreation areas (1.3)", "OSM golf courses and winter resorts polygons"),
        ],
    },
    "agriculture": {
        "iucn": 2,
        "threats": [
            ("Annual/per. non-timber croplands (2.1)",
             "ESA CCI land cover 300 (crop), Global Cropland Database, Global Cropland "
             "Intensity, Global Cropland Extent Product"),
            ("Wood & pulp plantations (2.2)", "Tree plantations, Global land cover"),
            ("Livestock farming & ranching (2.3)",
             "ESA CCI land cover 300 (pasture), Gridded Livestock of the World v4"),
        ],
    },
    "energy-mining": {
        "iucn": 3,
        "threats": [
            ("Oil & gas production (3.1)",
             "Nighttime flares from DMSP/OLS and VIIRS, OSM oil/gas well points, Oil and Gas "
             "Infrastructure Mapping database"),
            ("Mining & quarrying (3.2)", "Global mining areas v2, OSM quarry polygons"),
            ("Renewable energy (3.3)",
             "OSM windmills points, World Resources Institute renewable power plants v1.3, "
             "TransitionZero Solar Mapper"),
        ],
    },
    "transportation": {
        "iucn": 4,
        "threats": [
            ("Roads & railways (4.1)",
             "OSM highway, primary, secondary/tertiary, residential, and two-track features; "
             "OSM railway features"),
            ("Utility infrastructure & service lines (4.2)",
             "OSM power line features, nighttime lights from DMSP/OLS, nighttime lights "
             "VIIRS v2.1"),
        ],
    },
    "biological-resource-use": {
        "iucn": 5,
        "threats": [
            ("Logging & wood harvesting (5.3)",
             "Global forest loss v1.11, Global land cover, MODIS burned area"),
        ],
    },
    "human-accessibility": {
        "iucn": 6,
        "threats": [
            ("Human accessibility (6.1)",
             "Population densities from GHSL, OSM recreational trails/paths"),
        ],
    },
    "natural-systems-modification": {
        "iucn": 7,
        "threats": [
            ("Dams & water management/use (7.2)",
             "Reservoir polygons from GRanD v1.3, GeoDAR v1.1, ESA water mask v4"),
        ],
    },
    "pollution": {
        "iucn": 9,
        "threats": [
            ("Garbage & solid waste (9.4)", "OSM landfill polygons"),
            ("Air pollution (9.5)", "ESA Sentinel-5P nitrogen dioxide"),
        ],
    },
}


def table5(collection: str) -> dict[int, float | None]:
    return dict(zip(YEARS, TABLE5[collection]))

# One place per collection for the documented recipes: a 0.5 degree box
# (west, north, east, south: GDAL's projWin order) where the class is
# present, named for the reader. Chosen by this mirror, not by the paper.
PLACES = {
    "overall": ("the Pearl River Delta, China", [113.0, 23.3, 113.5, 22.8]),
    "agriculture": ("cropland in Mato Grosso, Brazil", [-55.9, -12.4, -55.4, -12.9]),
    "built-up": ("Lagos, Nigeria", [3.15, 6.75, 3.65, 6.25]),
    "energy-mining": ("the Athabasca oil sands, Alberta, Canada", [-111.8, 57.3, -111.3, 56.8]),
    "biological-resource-use": ("logged forest in Sarawak, Malaysia", [113.5, 2.8, 114.0, 2.3]),
    "human-accessibility": ("the countryside west of Nairobi, Kenya", [36.3, -0.9, 36.8, -1.4]),
    "natural-systems-modification": ("the Three Gorges reservoir, China",
                                     [110.2, 31.2, 110.7, 30.7]),
    "pollution": ("Delhi, India", [76.9, 28.9, 77.4, 28.4]),
    "transportation": ("the Ruhr, Germany", [6.8, 51.7, 7.3, 51.2]),
}
