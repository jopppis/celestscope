type PaginatedResponse<T> = {
  data: T[]
  count: number
}

/**
 * Fetches all records using repeated paginated calls with a small page size.
 */
export const fetchAllPaginated = async <T>(
  fetchPage: (skip: number, limit: number) => Promise<PaginatedResponse<T>>,
  pageSize: number
): Promise<PaginatedResponse<T>> => {
  const allItems: T[] = []
  let totalCount = 0
  let skip = 0

  while (true) {
    const page = await fetchPage(skip, pageSize)
    totalCount = page.count
    allItems.push(...page.data)

    if (allItems.length >= totalCount || page.data.length === 0) {
      break
    }

    skip += pageSize
  }

  return {
    data: allItems,
    count: totalCount,
  }
}
