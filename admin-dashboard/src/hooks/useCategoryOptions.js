import { useEffect, useState } from 'react'
import { getFoodCategories } from '../services/api'

// Existing category names, for suggestions in the food forms.
export default function useCategoryOptions() {
  const [categories, setCategories] = useState([])

  useEffect(() => {
    getFoodCategories()
      .then(setCategories)
      .catch(() => setCategories([])) // suggestions are optional
  }, [])

  return categories
}
