import React from 'react';
import { formatDistanceToNow } from 'date-fns';

const GiveawayCard = ({ giveaway, onStatusChange }) => {
  const getStatusColor = (status) => {
    const colors = {
      new: 'bg-green-500',
      entered: 'bg-blue-500',
      expired: 'bg-gray-500',
      ignored: 'bg-red-500',
    };
    return colors[status] || 'bg-gray-500';
  };

  const getStatusLabel = (status) => {
    return status.charAt(0).toUpperCase() + status.slice(1);
  };

  const getEffortColor = (score) => {
    if (score <= 3) return 'text-green-400';
    if (score <= 6) return 'text-yellow-400';
    return 'text-red-400';
  };

  const handleStatusChange = (newStatus) => {
    onStatusChange(giveaway.id, newStatus);
  };

  return (
    <div className="bg-cs2-dark border border-gray-700 rounded-lg p-4 hover:border-cs2-orange transition-colors">
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-2">
            {giveaway.platform === 'youtube' && (
              <svg className="w-5 h-5 text-red-500" fill="currentColor" viewBox="0 0 24 24">
                <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/>
              </svg>
            )}
            <span className={`px-2 py-1 rounded text-xs font-medium ${getStatusColor(giveaway.status)} text-white`}>
              {getStatusLabel(giveaway.status)}
            </span>
            <span className={`text-sm font-medium ${getEffortColor(giveaway.effort_score)}`}>
              Effort: {giveaway.effort_score}/10
            </span>
          </div>
          <h3 className="text-lg font-semibold text-white mb-1 line-clamp-2">
            {giveaway.title}
          </h3>
          {giveaway.channel_name && (
            <p className="text-sm text-gray-400">by {giveaway.channel_name}</p>
          )}
        </div>
      </div>

      {/* Prize */}
      {giveaway.prize_description && (
        <div className="mb-3">
          <span className="inline-block bg-cs2-orange/20 text-cs2-orange px-3 py-1 rounded-full text-sm font-medium">
            🎁 {giveaway.prize_description}
          </span>
        </div>
      )}

      {/* Requirements */}
      {giveaway.requirements && giveaway.requirements.length > 0 && (
        <div className="mb-3">
          <p className="text-xs text-gray-400 mb-1 flex items-center gap-1">
            <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
            Requirements:
          </p>
          <ul className="space-y-1">
            {giveaway.requirements.slice(0, 3).map((req, idx) => (
              <li key={idx} className="text-sm text-gray-300 flex items-start">
                <span className="text-cs2-orange mr-2">•</span>
                {req}
              </li>
            ))}
            {giveaway.requirements.length > 3 && (
              <li className="text-sm text-gray-400 italic">
                +{giveaway.requirements.length - 3} more...
              </li>
            )}
          </ul>
        </div>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between pt-3 border-t border-gray-700">
        <div className="flex items-center gap-4 text-xs text-gray-400">
          {giveaway.end_date && (
            <span className="flex items-center gap-1">
              <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
              Ends {formatDistanceToNow(new Date(giveaway.end_date), { addSuffix: true })}
            </span>
          )}
          <span>
            {formatDistanceToNow(new Date(giveaway.created_at), { addSuffix: true })}
          </span>
        </div>
      </div>

      {/* Actions */}
      <div className="flex gap-2 mt-4">
        <a
          href={giveaway.url}
          target="_blank"
          rel="noopener noreferrer"
          className="flex-1 bg-cs2-orange hover:bg-cs2-orange/80 text-white px-4 py-2 rounded font-medium text-sm flex items-center justify-center gap-2 transition-colors"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
          </svg>
          Open
        </a>

        {giveaway.status === 'new' && (
          <button
            onClick={() => handleStatusChange('entered')}
            className="flex-1 bg-cs2-blue hover:bg-cs2-blue/80 text-white px-4 py-2 rounded font-medium text-sm transition-colors"
          >
            Mark Entered
          </button>
        )}

        {giveaway.status !== 'ignored' && (
          <button
            onClick={() => handleStatusChange('ignored')}
            className="bg-gray-700 hover:bg-gray-600 text-white px-4 py-2 rounded font-medium text-sm transition-colors"
          >
            Ignore
          </button>
        )}
      </div>
    </div>
  );
};

export default GiveawayCard;