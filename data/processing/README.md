# DataSummaryGenerator Class

A comprehensive data analysis tool for educational program datasets. This class provides methods to analyze various aspects of educational program data including program types, school types, fields, pricing, and specializations.

## Features

- **Basic Statistics**: Total programs, unique schools count
- **Program Type Distribution**: Analysis of different program types (Bachelor, Master, etc.)
- **School Type Distribution**: Analysis of school types (Public, Private, etc.)
- **Field Analysis**: Distribution of academic fields
- **Price Analysis**: Comprehensive pricing information and distribution
- **Specialization Analysis**: Program specialization patterns
- **Top Schools**: Schools with the most programs

## Installation

No additional packages required beyond Python standard library. The class uses:
- `json` for data loading
- `collections.Counter` for counting operations
- `typing` for type hints

## Basic Usage

### Method 1: Using a data file path

```python
from summary_generator import DataSummaryGenerator

# Initialize with data file path
generator = DataSummaryGenerator(data_path='path/to/your/data.json')

# Generate complete summary with console output
summary = generator.generate_complete_summary(print_summary=True)
```

### Method 2: Using preloaded data

```python
from summary_generator import DataSummaryGenerator

# Your data as a list of dictionaries
data = [
    {
        'program': 'Computer Science',
        'school': 'Tech University',
        'school_type': 'Public',
        'program_type': 'Bachelor',
        'field': 'Technology',
        'price_range': '€10000-€15000',
        'specializations': ['AI', 'Web Development']
    },
    # ... more programs
]

# Initialize with preloaded data
generator = DataSummaryGenerator(data=data)

# Generate summary without console output
summary = generator.generate_complete_summary(print_summary=False)
```

## Individual Analysis Methods

You can call specific analysis methods independently:

```python
# Basic statistics
basic_stats = generator.get_basic_statistics()
print(f"Total programs: {basic_stats['total_programs']}")

# Program type distribution
program_types = generator.get_program_type_distribution()
for prog_type, info in program_types.items():
    print(f"{prog_type}: {info['count']} ({info['percentage']:.1f}%)")

# Price analysis
price_info = generator.get_price_analysis()
if 'min_price' in price_info:
    print(f"Price range: €{price_info['min_price']:,} - €{price_info['max_price']:,}")

# Top schools
top_schools = generator.get_top_schools(top_n=5)
for school, count in top_schools.items():
    print(f"{school}: {count} programs")

# Field distribution
fields = generator.get_field_distribution(top_n=10)
for field, info in fields.items():
    print(f"{field}: {info['count']} programs")

# Specialization analysis
spec_analysis = generator.get_specialization_analysis()
if 'top_specializations' in spec_analysis:
    for spec, count in spec_analysis['top_specializations'].items():
        print(f"{spec}: {count} programs")
```

## Data Format

The expected data format is a list of dictionaries with the following fields:

```json
[
    {
        "program": "Program Name",
        "school": "School Name",
        "school_type": "Public/Private",
        "program_type": "Bachelor/Master/etc",
        "field": "Academic Field",
        "price_range": "€10000-€15000" or "€10000" or "Price not available",
        "specializations": ["Specialization 1", "Specialization 2"] or []
    }
]
```

## Output Structure

The `generate_complete_summary()` method returns a dictionary with the following structure:

```python
{
    'basic_statistics': {
        'total_programs': int,
        'unique_schools': int
    },
    'program_type_distribution': {
        'Bachelor': {'count': int, 'percentage': float},
        'Master': {'count': int, 'percentage': float},
        # ...
    },
    'school_type_distribution': {
        'Public': {'count': int, 'percentage': float},
        'Private': {'count': int, 'percentage': float},
        # ...
    },
    'field_distribution': {
        'Field Name': {'count': int, 'percentage': float},
        # ... top 10 fields
    },
    'price_analysis': {
        'programs_with_prices': int,
        'programs_without_prices': int,
        'percentage_with_prices': float,
        'percentage_without_prices': float,
        'min_price': int,  # if price data available
        'max_price': int,
        'avg_min_price': float,
        'avg_max_price': float,
        'price_distribution': {
            'budget': {'count': int, 'percentage': float, 'threshold': str},
            'mid_range': {'count': int, 'percentage': float, 'threshold': str},
            'premium': {'count': int, 'percentage': float, 'threshold': str}
        }
    },
    'specialization_analysis': {
        'programs_with_specializations': int,
        'programs_without_specializations': int,
        'percentage_with_specializations': float,
        'percentage_without_specializations': float,
        'avg_specializations_per_program': float,  # if specialization data available
        'max_specializations_per_program': int,
        'program_with_most_specializations': {
            'program': str,
            'school': str,
            'specialization_count': int
        },
        'top_specializations': {
            'Specialization Name': int,
            # ... top 10 specializations
        }
    },
    'top_schools': {
        'School Name': int,
        # ... top 5 schools
    }
}
```

## Error Handling

The class includes proper error handling:

- Validates that either `data_path` or `data` is provided (but not both)
- Handles missing or malformed price data gracefully
- Skips empty or invalid specialization data
- Provides meaningful error messages for file loading issues

## Backward Compatibility

The script can still be run directly for backward compatibility:

```bash
python summary_generator.py
```

This will attempt to load data from the default path and generate a complete summary.

## Examples

See `example_usage.py` for comprehensive examples of how to use the class in different scenarios.
