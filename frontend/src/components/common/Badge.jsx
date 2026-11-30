import React from 'react';

const CATEGORY_COLORS = {
  programming_languages: 'bg-blue-50 text-blue-700 border-blue-200',
  frameworks: 'bg-purple-50 text-purple-700 border-purple-200',
  databases: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  cloud: 'bg-sky-50 text-sky-700 border-sky-200',
  machine_learning: 'bg-amber-50 text-amber-700 border-amber-200',
  tools: 'bg-slate-100 text-slate-700 border-slate-200',
};

const PRIORITY_COLORS = {
  HIGH: 'bg-rose-50 text-rose-700 border-rose-200 font-semibold',
  MEDIUM: 'bg-amber-50 text-amber-700 border-amber-200',
  LOW: 'bg-slate-100 text-slate-600 border-slate-200',
};

const STATUS_COLORS = {
  COMPLETED: 'bg-emerald-50 text-emerald-700 border-emerald-200 font-medium',
  IN_PROGRESS: 'bg-brand-50 text-brand-700 border-brand-200 font-medium',
  NOT_STARTED: 'bg-slate-100 text-slate-600 border-slate-200',
};

export default function Badge({
  children,
  variant = 'default',
  category,
  priority,
  status,
  size = 'md',
  className = '',
}) {
  let styleClasses = 'bg-slate-100 text-slate-700 border-slate-200';

  if (category && CATEGORY_COLORS[category]) {
    styleClasses = CATEGORY_COLORS[category];
  } else if (priority && PRIORITY_COLORS[priority]) {
    styleClasses = PRIORITY_COLORS[priority];
  } else if (status && STATUS_COLORS[status]) {
    styleClasses = STATUS_COLORS[status];
  } else {
    switch (variant) {
      case 'success':
        styleClasses = 'bg-emerald-50 text-emerald-700 border-emerald-200';
        break;
      case 'warning':
        styleClasses = 'bg-amber-50 text-amber-700 border-amber-200';
        break;
      case 'danger':
        styleClasses = 'bg-rose-50 text-rose-700 border-rose-200';
        break;
      case 'info':
        styleClasses = 'bg-sky-50 text-sky-700 border-sky-200';
        break;
      case 'brand':
        styleClasses = 'bg-brand-50 text-brand-700 border-brand-200';
        break;
      default:
        styleClasses = 'bg-slate-100 text-slate-700 border-slate-200';
    }
  }

  const sizes = {
    sm: 'text-[11px] px-2 py-0.5',
    md: 'text-xs px-2.5 py-1',
    lg: 'text-sm px-3 py-1.5',
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md border tracking-tight ${styleClasses} ${
        sizes[size] || sizes.md
      } ${className}`}
    >
      {children}
    </span>
  );
}
