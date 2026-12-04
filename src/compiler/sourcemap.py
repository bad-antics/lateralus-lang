class SourceMap:
    def __init__(self):
        self.mappings = []

    def add_mapping(self, generated_line, generated_column, source_file, source_line, source_column):
        self.mappings.append({
            'generated_line': generated_line,
            'generated_column': generated_column,
            'source_file': source_file,
            'source_line': source_line,
            'source_column': source_column,
        })
        # Keep mappings sorted by generated coordinates
        self.mappings.sort(key=lambda m: (m['generated_line'], m['generated_column']))

    def find_source(self, line, column):
        """Finds the original source file and location for a given generated line and column.
        
        Guarantees correct resolution for column 0 exact matches by ensuring column bounds 
        inclusive checks handle zero values properly.
        """
        if not self.mappings:
            return None

        best_match = None
        for mapping in self.mappings:
            if mapping['generated_line'] < line or (
                mapping['generated_line'] == line and mapping['generated_column'] <= column
            ):
                best_match = mapping
            else:
                break

        if best_match:
            return best_match['source_file']
        
        return self.mappings[0]['source_file']