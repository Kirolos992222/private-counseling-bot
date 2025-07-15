#!/usr/bin/env python3
"""
Quick script to generate markdown files for counselling bot programs.
"""

import os
import sys

# Add the scripts directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from markdown_generator import ProgramMarkdownGenerator

def main():
    # Default paths
    data_file = "/Users/omar/counselling-bot/data/processed/data_with_specializations_and_prices.json"
    output_dir = "/Users/omar/counselling-bot/markdown_output"
    
    print("🚀 Starting Markdown Generation for Counselling Bot Programs")
    print(f"📂 Data file: {data_file}")
    print(f"📁 Output directory: {output_dir}")
    
    # Check if data file exists
    if not os.path.exists(data_file):
        print(f"❌ Error: Data file not found: {data_file}")
        print("Available data files:")
        data_dir = "/Users/omar/counselling-bot/data/processed/"
        if os.path.exists(data_dir):
            for file in os.listdir(data_dir):
                if file.endswith('.json'):
                    print(f"  - {os.path.join(data_dir, file)}")
        return 1
    
    # Create generator and generate files
    generator = ProgramMarkdownGenerator(data_file, output_dir)
    
    try:
        print("\n📊 Loading data...")
        generator.load_data()
        
        print("\n📝 Generating markdown files...")
        generator.generate_all_markdown()
        
        print(f"\n✅ Success! Check the '{output_dir}' directory for:")
        print(f"  - README.md (index of all programs)")
        print(f"  - statistics.md (summary statistics)")
        print(f"  - Individual program markdown files")
        
        # Show some sample files
        print(f"\n📄 Sample generated files:")
        markdown_files = [f for f in os.listdir(output_dir) if f.endswith('.md')]
        for i, file in enumerate(markdown_files[:5]):
            print(f"  - {file}")
        if len(markdown_files) > 5:
            print(f"  ... and {len(markdown_files) - 5} more files")
        
        return 0
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1

if __name__ == "__main__":
    exit(main())
