import React from 'react';

const FilterBar = ({ filters, onFilterChange, onRefresh, isRefreshing }) => {
  return (
    <div className="bg-cs2-dark border border-gray-700 rounded-lg p-4 mb-6">
      <div className="flex items-center gap-4 flex-wrap">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium text-gray-300">Filters:</span>
        </div>

        {/* Status Filter */}
        <select
          value={filters.status || ''}
          onChange={(e) => onFilterChange('status', e.target.value || null)}
          className="bg-cs2-darker border border-gray-600 text-white rounded px-3 py-2 text-sm focus:outline-none focus:border-cs2-orange"
        >
          <option value="">All Statuses</option>
          <option value="new">New</option>
          <option value="entered">Entered</option>
          <option value="expired">Expired</option>
          <option value="ignored">Ignored</option>
        </select>

        {/* Platform Filter */}
        <select
          value={filters.platform || ''}
          onChange={(e) => onFilterChange('platform', e.target.value || null)}
          className="bg-cs2-darker border border-gray-600 text-white rounded px-3 py-2 text-sm focus:outline-none focus:border-cs2-orange"
        >
          <option value="">All Platforms</option>
          <option value="youtube">YouTube</option>
          <option value="reddit">Reddit</option>
          <option value="twitter">Twitter</option>
          <option value="discord">Discord</option>
        </select>

        {/* Sort By */}
        <select
          value={filters.sort_by || 'created_at'}
          onChange={(e) => onFilterChange('sort_by', e.target.value)}
          className="bg-cs2-darker border border-gray-600 text-white rounded px-3 py-2 text-sm focus:outline-none focus:border-cs2-orange"
        >
          <option value="created_at">Newest First</option>
          <option value="end_date">Ending Soon</option>
          <option value="effort_score">Easiest First</option>
        </select>

        <div className="ml-auto">
          <button
            onClick={onRefresh}
            disabled={isRefreshing}
            className="flex items-center gap-2 bg-cs2-orange hover:bg-cs2-orange/80 disabled:bg-gray-600 text-white px-4 py-2 rounded font-medium text-sm transition-colors"
          >
            <svg
              className={`w-4 h-4 ${isRefreshing ? 'animate-spin' : ''}`}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            {isRefreshing ? 'Scraping...' : 'Scrape Now'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default FilterBar;