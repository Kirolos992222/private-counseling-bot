#!/usr/bin/env python3
"""
Create JSON Documents from Educational Programs

This script converts program data into structured JSON Document objects for ChromaDB storage.
Each program becomes a document with structured JSON content and metadata.
JSON format is more efficient for LLM filtering and processing compared to markdown.
"""

import json
import os
from typing import Dict, List, Any
import re

class JSONDocumentCreator:
    """Creates JSON Document objects from program data for ChromaDB."""
    
    def __init__(self, data_file: str):
        """Initialize with data file path."""
        self.data_file = data_file
        self.programs = []
        
    def load_data(self) -> None:
        """Load program data from JSON file."""
        with open(self.data_file, 'r', encoding='utf-8') as f:
            self.programs = json.load(f)
        print(f"Loaded {len(self.programs)} programs")
    
    def extract_program_type(self, program_name: str) -> str:
        """Extract program type from program name."""
        name_lower = program_name.lower()
        
        if name_lower.startswith('msc'):
            return 'MSc'
        elif name_lower.startswith('mba'):
            return 'MBA'
        elif name_lower.startswith('bachelor'):
            return 'Bachelor'
        elif name_lower.startswith('bba'):
            return 'BBA'
        elif name_lower.startswith('bts'):
            return 'BTS'
        elif 'master' in name_lower and 'mastère' not in name_lower:
            return 'Master'
        elif 'mastère' in name_lower:
            return 'Mastère'
        elif name_lower.startswith('licence'):
            return 'Licence'
        elif name_lower.startswith('diplôme'):
            return 'Diplôme'
        elif 'cycle' in name_lower or 'prépa' in name_lower:
            return 'Preparatory'
        elif 'formation' in name_lower:
            return 'Formation'
        else:
            return 'Other'
    
    def normalize_value(self, value: Any) -> Any:
        """Normalize values for consistent JSON structure."""
        if value is None or value == "" or value == "0":
            return None
        
        if isinstance(value, str):
            # Handle list-like strings
            if value.startswith('[') and value.endswith(']'):
                try:
                    return eval(value)
                except:
                    return [value.strip('[]')]
            return value.strip()
        
        if isinstance(value, list):
            return [self.normalize_value(v) for v in value if v]
        
        return value
    
    def extract_structured_data(self, program: Dict[str, Any]) -> Dict[str, Any]:
        """Extract and structure program data for JSON format."""
        # Basic information
        structured = {
            "program_name": program.get('program', '').strip(),
            "school_name": program.get('school', '').strip(),
            "school_type": program.get('school_type', '').strip(),
            "field": program.get('field', '').strip(),
            "program_type": program.get('program_type', '').strip(),
            "price_range": program.get('price_range', '').strip(),
            "rank": program.get('rank', '').strip() if program.get('rank', '').strip() != "0" else None,
        }
        
        # Handle specializations
        specializations = program.get('specializations', '')
        if specializations and specializations != "no specializations":
            if isinstance(specializations, list):
                structured["specializations"] = specializations
            else:
                structured["specializations"] = [specializations]
        else:
            structured["specializations"] = None
        
        # Aggregate data from all years
        all_year_data = []
        for year_key in ['year_1', 'year_2', 'year_3', 'year_4', 'year_5']:
            if year_key in program and program[year_key]:
                all_year_data.extend(program[year_key])
        
        # Extract aggregated information
        campuses = set()
        durations = set()
        entry_levels = set()
        languages = set()
        alternance_options = set()
        prices = set()
        
        for entry in all_year_data:
            # Campuses
            if 'campus' in entry and entry['campus']:
                campus_val = self.normalize_value(entry['campus'])
                if isinstance(campus_val, list):
                    campuses.update(campus_val)
                else:
                    campuses.add(campus_val)
            
            # Durations
            if 'duration' in entry and entry['duration']:
                try:
                    duration_float = float(entry['duration'])
                    durations.add(duration_float)
                except (ValueError, TypeError):
                    pass
            
            # Entry levels
            if 'entry_level' in entry and entry['entry_level']:
                level_val = self.normalize_value(entry['entry_level'])
                if isinstance(level_val, list):
                    entry_levels.update(level_val)
                else:
                    entry_levels.add(level_val)
            
            # Languages
            if 'intake_language' in entry and entry['intake_language']:
                languages.add(entry['intake_language'])
            
            # Alternance
            if 'alternance' in entry and entry['alternance']:
                alternance_options.add(entry['alternance'])
            
            # Prices
            if 'price' in entry and entry['price'] and entry['price'] != "0":
                try:
                    price_val = float(entry['price'])
                    prices.add(price_val)
                except (ValueError, TypeError):
                    pass
        
        # Add aggregated data
        structured["campuses"] = sorted(list(campuses)) if campuses else None
        structured["durations"] = sorted(list(durations)) if durations else None
        structured["entry_levels"] = sorted(list(entry_levels)) if entry_levels else None
        structured["languages"] = sorted(list(languages)) if languages else None
        structured["alternance_options"] = sorted(list(alternance_options)) if alternance_options else None
        structured["prices"] = sorted(list(prices)) if prices else None
        
        # Add detailed year information (structured)
        if all_year_data:
            year_details = {}
            for year_num in range(1, 6):
                year_key = f"year_{year_num}"
                if year_key in program and program[year_key]:
                    year_details[year_key] = []
                    for entry in program[year_key]:
                        cleaned_entry = {}
                        for key, value in entry.items():
                            normalized_val = self.normalize_value(value)
                            if normalized_val is not None:
                                cleaned_entry[key] = normalized_val
                        if cleaned_entry:
                            year_details[year_key].append(cleaned_entry)
            
            structured["year_details"] = year_details if year_details else None
        else:
            structured["year_details"] = None
        
        # Remove empty fields
        return {k: v for k, v in structured.items() if v is not None}
    
    def create_document(self, program: Dict[str, Any], doc_id: str) -> Dict[str, Any]:
        """Create a structured JSON Document for ChromaDB."""
        # Extract structured data
        structured_data = self.extract_structured_data(program)
        
        # Get program type (fallback to extraction if not available)
        program_type = structured_data.get('program_type')
        if not program_type:
            program_type = self.extract_program_type(structured_data.get('program_name', ''))
            structured_data['program_type'] = program_type
        
        # Create the document with JSON content
        document = {
            'page_content': json.dumps(structured_data, ensure_ascii=False, separators=(',', ':')),
            'metadata': {
                'id': doc_id,
                'program_type': program_type,
                'school_type': structured_data.get('school_type', 'Unknown'),
                'school_name': structured_data.get('school_name', 'Unknown School'),
                'program_name': structured_data.get('program_name', 'Unknown Program'),
                'format': 'json'  # Indicates this is JSON format
            }
        }
        
        return document
    
    def create_all_documents(self) -> List[Dict[str, Any]]:
        """Create JSON Document objects for all programs."""
        if not self.programs:
            self.load_data()
        
        documents = []
        
        for i, program in enumerate(self.programs):
            doc_id = f"program_{i+1:04d}"  # e.g., program_0001, program_0002
            document = self.create_document(program, doc_id)
            documents.append(document)
        
        print(f"Created {len(documents)} JSON document objects")
        return documents
    
    def save_documents_json(self, output_file: str) -> None:
        """Save documents as JSON for inspection."""
        documents = self.create_all_documents()
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(documents, f, indent=2, ensure_ascii=False)
        
        print(f"Saved JSON documents to {output_file}")
    
    def get_sample_documents(self, count: int = 5) -> List[Dict[str, Any]]:
        """Get a sample of documents for testing."""
        documents = self.create_all_documents()
        return documents[:count]
    
    def compare_formats(self, original_markdown_file: str = None) -> None:
        """Compare JSON vs Markdown format efficiency."""
        documents = self.create_all_documents()
        
        # Calculate JSON stats
        json_content = json.dumps(documents, ensure_ascii=False)
        json_size = len(json_content.encode('utf-8'))
        avg_json_tokens = len(json_content.split()) / len(documents) if documents else 0
        
        print("\n📊 JSON Format Analysis:")
        print(f"Total size: {json_size:,} bytes")
        print(f"Average tokens per document: ~{avg_json_tokens:.0f}")
        print(f"Total documents: {len(documents)}")
        
        # Show sample structured data
        if documents:
            sample_doc = documents[0]
            sample_data = json.loads(sample_doc['page_content'])
            print(f"\n📋 Sample JSON Structure:")
            print(f"Keys available: {list(sample_data.keys())}")
            print(f"Sample metadata: {sample_doc['metadata']}")


def main():
    """Main function to create JSON documents."""
    data_file = "/Users/omar/counselling-bot/data/processed/data_with_program_type.json"
    output_file = "/Users/omar/counselling-bot/data/processed/chroma_documents_json.json"
    
    print("🚀 Creating JSON Document objects...")
    
    creator = JSONDocumentCreator(data_file)
    
    # Create and save documents
    creator.save_documents_json(output_file)
    
    # Show comparison and sample
    creator.compare_formats()
    
    # Show sample documents
    print("\n📄 Sample JSON documents:")
    samples = creator.get_sample_documents(2)
    
    for i, doc in enumerate(samples, 1):
        print(f"\n--- Document {i} ---")
        print(f"ID: {doc['metadata']['id']}")
        print(f"Metadata: {doc['metadata']}")
        
        # Parse and show structured content
        content = json.loads(doc['page_content'])
        print(f"Structured Content Preview:")
        for key, value in list(content.items())[:5]:  # Show first 5 fields
            if isinstance(value, (list, dict)):
                print(f"  {key}: {type(value).__name__} with {len(value) if hasattr(value, '__len__') else 'N/A'} items")
            else:
                print(f"  {key}: {value}")
        if len(content) > 5:
            print(f"  ... and {len(content) - 5} more fields")
    
    print(f"\n✅ All JSON documents saved to: {output_file}")
    print("\n🎯 JSON Format Benefits:")
    print("  ✅ Structured data for precise filtering")
    print("  ✅ Smaller token count than markdown")
    print("  ✅ Easy programmatic access to specific fields")
    print("  ✅ Better for complex multi-filter queries")
    print("  ✅ Consistent field naming and structure")
    
    print("\n🔧 Integration Steps:")
    print("  1. Update your retriever to use the JSON documents")
    print("  2. Modify prompts to expect JSON input format")
    print("  3. Update filtering logic to parse JSON fields")
    print("  4. Test with existing queries to verify accuracy")


if __name__ == "__main__":
    main()
