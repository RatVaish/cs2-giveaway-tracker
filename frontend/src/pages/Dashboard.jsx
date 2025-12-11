import React, { useState, useEffect } from 'react';
import GiveawayCard from '../components/GiveawayCard';
import StatsCard from '../components/StatsCard';
import FilterBar from '../components/FilterBar';
import { giveawayService } from '../services/api';

const Dashboard = () => {
  const [giveaways, setGiveaways] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [filters, setFilters] = useState({
    status: null,
    platform: null,
    sort_by: 'created_at',
  });

  useEffect(() => {
    loadGiveaways();
    loadStats();
  }, [filters]);

  const loadGiveaways = async () => {
    try {
      setLoading(true);
      const data = await giveawayService.getGiveaways(filters);
      setGiveaways(data);
    } catch (error) {
      console.error('Error loading giveaways:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadStats = async () => {
    try {
      const data = await giveawayService.getStats();
      setStats(data);
    } catch (error) {
      console.error('Error loading stats:', error);
    }
  };

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value }));
  };

  const handleRefresh = async () => {
    try {
      setIsRefreshing(true);
      await giveawayService.triggerYouTubeScrape();
      await loadGiveaways();
      await loadStats();
    } catch (error) {
      console.error('Error triggering scrape:', error);
    } finally {
      setIsRefreshing(false);
    }
  };

  const handleStatusChange = async (id, newStatus) => {
    try {
      await giveawayService.updateGiveaway(id, { status: newStatus });
      await loadGiveaways();
      await loadStats();
    } catch (error) {
      console.error('Error updating giveaway:', error);
    }
  };

  // Icons as simple SVG components
  const TrophyIcon = (props) => (
    <svg {...props} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4M7.835 4.697a3.42 3.42 0 001.946-.806 3.42 3.42 0 014.438 0 3.42 3.42 0 001.946.806 3.42 3.42 0 013.138 3.138 3.42 3.42 0 00.806 1.946 3.42 3.42 0 010 4.438 3.42 3.42 0 00-.806 1.946 3.42 3.42 0 01-3.138 3.138 3.42 3.42 0 00-1.946.806 3.42 3.42 0 01-4.438 0 3.42 3.42 0 00-1.946-.806 3.42 3.42 0 01-3.138-3.138 3.42 3.42 0 00-.806-1.946 3.42 3.42 0 010-4.438 3.42 3.42 0 00.806-1.946 3.42 3.42 0 013.138-3.138z" />
    </svg>
  );

  const GiftIcon = (props) => (
    <svg {...props} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v13m0-13V6a2 2 0 112 2h-2zm0 0V5.5A2.5 2.5 0 109.5 8H12zm-7 4h14M5 12a2 2 0 110-4h14a2 2 0 110 4M5 12v7a2 2 0 002 2h10a2 2 0 002-2v-7" />
    </svg>
  );

  const CheckCircleIcon = (props) => (
    <svg {...props} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
    </svg>
  );

  const XCircleIcon = (props) => (
    <svg {...props} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" />
    </svg>
  );

  return (
    <div className="min-h-screen bg-cs2-darker">
      {/* Header */}
      <header className="bg-cs2-dark border-b border-gray-700">
        <div className="max-w-7xl mx-auto px-4 py-6">
          <div className="flex items-center gap-3">
            <TrophyIcon className="w-8 h-8 text-cs2-orange" />
            <div>
              <h1 className="text-3xl font-bold text-white">CS2 Giveaway Tracker</h1>
              <p className="text-gray-400 text-sm">Never miss a CS2 skin giveaway again</p>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 py-8">
        {/* Stats */}
        {stats && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            <StatsCard
              title="Total Giveaways"
              value={stats.total}
              icon={GiftIcon}
              color="cs2-orange"
            />
            <StatsCard
              title="New"
              value={stats.new}
              icon={TrophyIcon}
              color="green-500"
            />
            <StatsCard
              title="Entered"
              value={stats.entered}
              icon={CheckCircleIcon}
              color="cs2-blue"
            />
            <StatsCard
              title="Ignored"
              value={stats.ignored}
              icon={XCircleIcon}
              color="gray-500"
            />
          </div>
        )}

        {/* Filters */}
        <FilterBar
          filters={filters}
          onFilterChange={handleFilterChange}
          onRefresh={handleRefresh}
          isRefreshing={isRefreshing}
        />

        {/* Giveaway Grid */}
        {loading ? (
          <div className="text-center py-12">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-4 border-gray-700 border-t-cs2-orange"></div>
            <p className="text-gray-400 mt-4">Loading giveaways...</p>
          </div>
        ) : giveaways.length === 0 ? (
          <div className="text-center py-12 bg-cs2-dark border border-gray-700 rounded-lg">
            <GiftIcon className="w-16 h-16 text-gray-600 mx-auto mb-4" />
            <p className="text-gray-400 text-lg">No giveaways found</p>
            <p className="text-gray-500 text-sm mt-2">Try adjusting your filters or scraping for new giveaways</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {giveaways.map((giveaway) => (
              <GiveawayCard
                key={giveaway.id}
                giveaway={giveaway}
                onStatusChange={handleStatusChange}
              />
            ))}
          </div>
        )}
      </main>
    </div>
  );
};

export default Dashboard;