def _exclude_ids(program_types, exclude, exclude_ids):
    """
    Returns filtering conditions based on 'program_types', "exclude", "exclude_ids"

    Args:
        - program_types, List[str]: program types to filter on
        - exclude, bool: whether to exclude the ids in 'exclude_ids'
        - exclude_ids, List[str]: the ids of the documents to exclude

    Returns:
        - filter_conditions, dict
    """
    filter_conditions = {}

    # Handle exclusion of IDs
    if exclude_ids:
        filter_conditions["id"] = {"$nin": exclude_ids}

    # Handle program type filtering
    if program_types:
        if exclude:
            # If exclude is True, exclude these program types
            filter_conditions["program_type"] = {"$nin": program_types}
        else:
            # If exclude is False, include only these program types
            filter_conditions["program_type"] = {"$in": program_types}

    # If we have multiple conditions, wrap them in $and
    if len(filter_conditions) > 1:
        return {"$and": [{key: value} for key, value in filter_conditions.items()]}

    return filter_conditions


def child_parent_retriever_search_params(program_types, k, exclude, exclude_ids):
    """
        returns a dict with keyword arguments for the retriever, mainly 'search_type' and 'search_kwargs'

        if 'program_types' is empty, apply filter to all program types available as a default
        else apply filter to all programs in 'program_types'

        Args:
            - program_types, List[str]: list of program types
            - k, int: number of docs that retriever will return
            - exclude, bool: whether to exclude the documents with ids in 'exclude_ids'
            - exclude_ids, list[str]: the ids of the documents that will be excluded

        Returns:
            search_params, Dict
        """
    search_params = {}
    filters = {}

    # if program types is not empty
    if program_types:
        search_params["search_type"] = "mmr"

        conditions = _exclude_ids(program_types, exclude, exclude_ids)

        search_params["search_kwargs"] = {
            "k": k,
            "filter": conditions,
            "lambda_mult": 0.7
        }

    else:
        filters["program_type"] = {
                "$in": [
                    "less selective master",
                    "Mastère Spécialisé®",
                    "MSc",
                    "BBA",
                    "Other",
                    "Bachelor",
                    "MBA",
                    "Cycle Préparatoire",
                    "BTS",
                ]
            }

        search_params["search_kwargs"] = {
            "k": k,
            "filter": filters
            }

    return search_params


def filter_retriever_search_params(program_types, k):
    """
        returns a dict with keyword arguments for the retriever, mainly 'search_type' and 'search_kwargs'

        if 'program_types' is empty apply filter to all program types available as a default
        else apply filter to all programs in 'program_types'

        Args:
            - program_types, List[str]: list of program types
            - k, int: number of docs that retriever will return

        Returns:
            search_params, Dict
        """
    search_params = {}
    filters = {}

    if len(program_types) == 0:

        filters["program_type"] = {
                "$in": [
                    "less selective master",
                    "Mastère Spécialisé®",
                    "MSc",
                    "BBA",
                    "Other",
                    "Bachelor",
                    "MBA",
                    "Cycle Préparatoire",
                    "BTS",
                ]
            }

        search_params["search_kwargs"] = {
            "k": k,
            "filter": filters
            }

    else:
        search_params["search_type"] =  "mmr"

        filters["program_type"] =  {"$in": program_types}

        search_params["search_kwargs"] =  {
            "k": k,
            "filter": filters,
            "lambda_mult": 0.7
        }

    return search_params
