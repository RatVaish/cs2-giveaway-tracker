import React from 'react';

const StatsCard = ({ title, value, icon: Icon, color = 'cs2-orange' }) => {
  const colorClasses = {
    'cs2-orange': 'text-cs2-orange bg-cs2-orange/20',
    'green-500': 'text-green-500 bg-green-500/20',
    'cs2-blue': 'text-cs2-blue bg-cs2-blue/20',
    'gray-500': 'text-gray-500 bg-gray-500/20',
  };

  const textColor = colorClasses[color]?.split(' ')[0] || 'text-cs2-orange';
  const bgColor = colorClasses[color]?.split(' ')[1] || 'bg-cs2-orange/20';

  return (
    <div className="bg-cs2-dark border border-gray-700 rounded-lg p-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-gray-400 text-sm font-medium mb-1">{title}</p>
          <p className={`text-3xl font-bold ${textColor}`}>{value}</p>
        </div>
        {Icon && (
          <div className={`${bgColor} p-3 rounded-lg`}>
            <Icon className={`w-6 h-6 ${textColor}`} />
          </div>
        )}
      </div>
    </div>
  );
};

export default StatsCard;