from get_tables import fetch_and_save_filtered_data
from data_loaders import load_tables
from create_mappings import create_mappings
from data_transformers import create_program_data
from data_enrichers import (
    add_specializations_and_prices,
    school_field_type_matcher,
    school_type_field_adder,
    program_mapper
)
from specialization_extractors import create_specializations_json


def run_full_pipeline():
    """
    Run the complete data processing pipeline.
    """
    print("\n" + "="*60)
    print(" STARTING FULL DATA PIPELINE")
    print("="*60 + "\n")
    
    
    print("Step 1: Fetching data from API...")
    fetch_and_save_filtered_data(output_path="data/raw/new_tables.json")
    print()
    
    print("Step 2: Loading tables...")
    tables = load_tables("data/raw/new_tables.json")
    print()
    
    print("Step 3: Creating mappings...")
    mappings = create_mappings(tables)
    print(" Mappings created")
    print()
    
    print("Step 4: Creating program data structure...")
    data = create_program_data(tables, mappings)
    print()
    
    print("Step 5: Adding specializations and prices...")
    data = add_specializations_and_prices(data)
    print()
    
    print("Step 6: Matching schools with types and fields...")
    school_field_type_matcher(data)
    print()
    
    print("Step 7: Adding school types and fields to programs...")
    data = school_type_field_adder(data)
    print()
    
    print("Step 8: Classifying programs and applying business rules...")
    data = program_mapper(data)
    print()
    
    print("intermediary step")
    specializations_data = create_specializations_json(data)
    print()
    
    print("="*60)
    print(f"PIPELINE COMPLETE - Processed {len(data)} programs and {len(specializations_data)} specializations")
    print("="*60 + "\n")
    
    return data


if __name__ == "__main__":
    run_full_pipeline()
