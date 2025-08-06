#!/usr/bin/env python3
"""
Create ChromaDB Documents from Educational Programs

This script converts program data into Document objects for ChromaDB storage.
Each program becomes a document with markdown content and structured metadata.
"""

import json
import os
import ast
from typing import Dict, List, Any
import re
from langchain_core.documents import Document

class ChromaDocumentCreator:
    """Creates ChromaDB Document objects from program data."""
    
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
    
    def generate_markdown_content(self, program: Dict[str, Any]) -> str:
        """Generate markdown content for a program using the same format as markdown_generator."""
        # Extract basic information
        program_name = program.get('program', 'Unknown Program')
        school = program.get('school', 'Unknown School')
        description = program.get('program_description', 'No description available')
        rank = program.get('rank', 'Not ranked')
        price_range = program.get('price_range', 'Price not available')
        school_type = program.get('school_type', 'Unknown')
        field = program.get('field', 'Unknown Field')
        program_type = program.get('program_type', 'Unknown Type')
        
        # Combine year data for comprehensive information
        all_year_data = []
        for year_key in ['year_1', 'year_2', 'year_3', 'year_4', 'year_5']:
            if year_key in program:
                all_year_data.extend(program[year_key])
        
        # Start building markdown
        markdown = f"# {program_name}\n\n"
        
        # Add metadata badges
        markdown += "## 📊 Program Overview\n\n"
        markdown += f"| Field | Value |\n"
        markdown += f"|-------|-------|\n"
        markdown += f"| **School** | {school} |\n"
        markdown += f"| **Program Type** | {program_type} |\n"
        markdown += f"| **Field** | {field} |\n"
        markdown += f"| **School Type** | {school_type} |\n"
        
        if rank and rank != "0" and rank != "":
            markdown += f"| **Ranking** | {rank} |\n"
        
        markdown += f"| **Price Range** | {price_range} |\n\n"
        
        # Add description
        markdown += "## 📝 Program Description\n\n"
        markdown += f"{description}\n\n"
        
        # Add specializations
        markdown += "## 🎯 Specializations\n\n"
        specializations = program.get('specializations', 'no specializations')
        if not specializations or specializations == "no specializations":
            markdown += "No specific specializations available\n\n"
        elif isinstance(specializations, list):
            if len(specializations) == 1:
                markdown += f"**Specialization:** {specializations[0]}\n\n"
            else:
                formatted = "\n".join([f"- {spec}" for spec in specializations])
                markdown += f"**Specializations:**\n{formatted}\n\n"
        else:
            markdown += f"**Specialization:** {specializations}\n\n"
        
        # Add practical information
        markdown += "## 📍 Practical Information\n\n"
        
        # Extract campus info
        all_campuses = set()
        for entry in all_year_data:
            if 'campus' in entry:
                campus_str = entry['campus']
                if isinstance(campus_str, str):
                    try:
                        campus_list = eval(campus_str) if campus_str.startswith('[') else [campus_str]
                        all_campuses.update(campus_list)
                    except:
                        all_campuses.add(campus_str)
                elif isinstance(campus_str, list):
                    all_campuses.update(campus_str)
        
        if all_campuses:
            markdown += f"**Campuses:** {', '.join(sorted(all_campuses))}\n\n"
        
        # Extract duration info
        durations = set()
        for entry in all_year_data:
            if 'duration' in entry:
                duration = entry['duration']
                if duration:
                    try:
                        duration_float = float(duration)
                        if duration_float == int(duration_float):
                            duration_str = f"{int(duration_float)} year{'s' if int(duration_float) > 1 else ''}"
                        else:
                            duration_str = f"{duration_float} year{'s' if duration_float > 1 else ''}"
                        durations.add(duration_str)
                    except (ValueError, TypeError):
                        durations.add(f"{duration} year(s)")
        
        if durations:
            markdown += f"**Duration:** {', '.join(sorted(durations))}\n\n"
        
        # Extract entry requirements
        entry_levels = set()
        for entry in all_year_data:
            if 'entry_level' in entry:
                level_str = entry['entry_level']
                if isinstance(level_str, str):
                    try:
                        level_list = eval(level_str) if level_str.startswith('[') else [level_str]
                        entry_levels.update(level_list)
                    except:
                        entry_levels.add(level_str)
                elif isinstance(level_str, list):
                    entry_levels.update(level_str)
        
        if entry_levels:
            markdown += f"**Entry Requirements:** {', '.join(sorted(entry_levels))}\n\n"
        
        # Extract language info
        languages = set()
        for entry in all_year_data:
            if 'intake_language' in entry:
                lang = entry['intake_language']
                if lang:
                    languages.add(lang)
        
        if languages:
            markdown += f"**Language:** {', '.join(sorted(languages))}\n\n"
        
        # Extract intake information
        all_intakes = set()
        for entry in all_year_data:
            if 'program_intake' in entry:
                intake_str = entry['program_intake']
                if intake_str and intake_str != "[]":
                    try:
                        # Handle string representation of lists
                        if isinstance(intake_str, str):
                            if intake_str.startswith('[') and intake_str.endswith(']'):
                                # Safely parse list string using ast.literal_eval
                                intake_list = ast.literal_eval(intake_str)
                            else:
                                intake_list = [intake_str]
                        elif isinstance(intake_str, list):
                            intake_list = intake_str
                        else:
                            intake_list = [str(intake_str)]
                        
                        # Filter out empty strings and normalize intake names
                        intake_list = [intake.strip().title() for intake in intake_list if intake and str(intake).strip()]
                        all_intakes.update(intake_list)
                    except:
                        # If parsing fails, treat as string and clean it up
                        if intake_str and intake_str != "[]":
                            cleaned_intake = str(intake_str).strip().title()
                            if cleaned_intake:
                                all_intakes.add(cleaned_intake)
        
        if all_intakes:
            # Sort intakes with common order (Fall, Spring, Summer, Winter)
            intake_order = {'Fall': 1, 'Spring': 2, 'Summer': 3, 'Winter': 4}
            sorted_intakes = sorted(all_intakes, key=lambda x: intake_order.get(x, 5))
            markdown += f"**Intake Periods:** {', '.join(sorted_intakes)}\n\n"
        
        # Extract alternance info
        alternance_options = set()
        for entry in all_year_data:
            if 'alternance' in entry:
                alt = entry['alternance']
                if alt:
                    alternance_options.add(alt)
        
        if alternance_options:
            status_map = {
                'Available': '✅ Available',
                'Not_Available': '❌ Not Available',
                'Alternance_Only': '⚠️ Alternance Only'
            }
            formatted = [status_map.get(status, status) for status in alternance_options]
            markdown += f"**Work-Study (Alternance):** {', '.join(formatted)}\n\n"
        
        # Add detailed year-by-year information if available
        if all_year_data:
            markdown += "## 📅 Detailed Program Information\n\n"
            
            for year_num in range(1, 6):
                year_key = f"year_{year_num}"
                if year_key in program and program[year_key]:
                    markdown += f"### Year {year_num}\n\n"
                    year_data = program[year_key]
                    
                    for i, entry in enumerate(year_data, 1):
                        if len(year_data) > 1:
                            markdown += f"**Option {i}:**\n\n"
                        
                        markdown += "| Attribute | Value |\n"
                        markdown += "|-----------|-------|\n"
                        
                        for key, value in entry.items():
                            if key and value:
                                # Format the key for display
                                display_key = key.replace('_', ' ').title()
                                if key == 'price':
                                    value = f"€{value}" if value != "0" else "Free (Alternance)"
                                elif key == 'duration':
                                    try:
                                        duration_float = float(value)
                                        if duration_float == int(duration_float):
                                            value = f"{int(duration_float)} year{'s' if int(duration_float) > 1 else ''}"
                                        else:
                                            value = f"{duration_float} year{'s' if duration_float > 1 else ''}"
                                    except (ValueError, TypeError):
                                        value = f"{value} year(s)"
                                elif key == 'alternance':
                                    status_map = {
                                        'Available': '✅ Available',
                                        'Not_Available': '❌ Not Available',
                                        'Alternance_Only': '⚠️ Alternance Only'
                                    }
                                    value = status_map.get(value, value)
                                elif key == 'program_intake':
                                    # Special formatting for intake periods
                                    if isinstance(value, str) and value.startswith('[') and value.endswith(']'):
                                        try:
                                            intake_list = ast.literal_eval(value)
                                            intake_order = {'Fall': 1, 'Spring': 2, 'Summer': 3, 'Winter': 4}
                                            sorted_intakes = sorted(intake_list, key=lambda x: intake_order.get(str(x).title(), 5))
                                            value = ', '.join([str(intake).title() for intake in sorted_intakes])
                                        except:
                                            value = str(value).strip('[]').replace("'", "").replace('"', '')
                                    elif isinstance(value, list):
                                        intake_order = {'Fall': 1, 'Spring': 2, 'Summer': 3, 'Winter': 4}
                                        sorted_intakes = sorted(value, key=lambda x: intake_order.get(str(x).title(), 5))
                                        value = ', '.join([str(intake).title() for intake in sorted_intakes])
                                    else:
                                        value = str(value).title()
                                    display_key = "Intake Periods"
                                elif key == 'intake_language':
                                    display_key = "Language"
                                    value = str(value).title()
                                
                                markdown += f"| {display_key} | {value} |\n"
                        
                        markdown += "\n"
        
        # Add footer with generation info
        markdown += "---\n\n"
        markdown += "*Generated automatically from program database*\n"
        
        return markdown
    
    def create_document(self, program: Dict[str, Any], doc_id: str) -> Dict[str, Any]:
        """Create a Document dictionary for ChromaDB."""
        program_name = program.get('program', 'Unknown Program')
        school = program.get('school', 'Unknown School')
        school_type = program.get('school_type', 'Unknown')
        
        # Get program type from data (fallback to extraction if not available)
        program_type = program.get('program_type')
        if not program_type:
            program_type = self.extract_program_type(program_name)
        
        # Generate markdown content
        page_content = self.generate_markdown_content(program)
        
        # Create document structure as dictionary
        document = {
            'page_content': page_content,
            'metadata': {
                'id': doc_id,
                'program_type': program_type,
                'school_type': school_type,
                'school_name': school
            }
        }
        return document
    
    def create_all_documents(self) -> List[Dict[str, Any]]:
        """Create Document objects for all programs."""
        if not self.programs:
            self.load_data()
        
        documents = []
        
        for i, program in enumerate(self.programs):
            doc_id = f"program_{i+1:04d}"  # e.g., program_0001, program_0002
            document = self.create_document(program, doc_id)
            documents.append(document)
        
        print(f"Created {len(documents)} document objects")
        return documents
    
    def save_documents_json(self, output_file: str) -> None:
        """Save documents as JSON for inspection."""
        documents = self.create_all_documents()
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(documents, f, indent=2, ensure_ascii=False)
        
        print(f"Saved documents to {output_file}")
    
    # def get_sample_documents(self, count: int = 5) -> List[Dict[str, Any]]:
    #     """Get a sample of documents for testing."""
    #     documents = self.create_all_documents()
    #     return documents[:count]


def main():
    """Main function to create ChromaDB documents."""
    data_file = "/Users/omar/counselling-bot/data/processed/data_with_program_type.json"
    output_file = "/Users/omar/counselling-bot/data/processed/chroma_documents.json"
    
    print("🚀 Creating ChromaDB Document objects...")
    
    creator = ChromaDocumentCreator(data_file)
    
    # Create and save documents
    creator.save_documents_json(output_file)
    
    # Show sample documents
    print("\n📄 Sample documents:")
    # samples = creator.get_sample_documents(3)
    
    # for i, doc in enumerate(samples, 1):
    #     print(f"\n--- Document {i} ---")
    #     print(f"ID: {doc['id']}")
    #     print(f"Metadata: {doc['metadata']}")
    #     print(f"Content Preview: {doc['page_content'][:200]}...")
    
    print(f"\n✅ All documents saved to: {output_file}")
    print("📋 Each document contains:")
    print("  - id: unique identifier")
    print("  - page_content: markdown description")
    print("  - metadata: id, program_type, school_type, school_name")


if __name__ == "__main__":
    main()
