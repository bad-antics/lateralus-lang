class Query:
    @staticmethod
    def _resolve_nested_key(item, key):
        if not isinstance(key, str):
            return item.get(key) if isinstance(item, dict) else getattr(item, key, None)
        
        parts = key.split('.')
        curr = item
        for part in parts:
            if curr is None:
                return None
            if isinstance(curr, dict):
                curr = curr.get(part)
            else:
                curr = getattr(curr, part, None)
        return curr

    @classmethod
    def join(cls, left_collection, right_collection, left_key, right_key):
        """
        Joins two collections based on left_key and right_key, supporting nested keys via dot-notation.
        """
        # Build an index for the right collection using the resolved nested right_key
        right_index = {}
        for r_item in right_collection:
            r_val = cls._resolve_nested_key(r_item, right_key)
            if r_val not in right_index:
                right_index[r_val] = []
            right_index[r_val].append(r_item)

        # Perform the join matching the resolved nested left_key against the right index
        result = []
        for l_item in left_collection:
            l_val = cls._resolve_nested_key(l_item, left_key)
            if l_val in right_index:
                for r_item in right_index[l_val]:
                    result.append((l_item, r_item))
                    
        return result