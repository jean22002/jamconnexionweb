export const UnreadMessagesBadge = ({ count, testId = "unread-messages-badge" }) => {
  if (!count) return null;
  return (
    <span
      data-testid={testId}
      className="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full w-5 h-5 flex items-center justify-center"
    >
      {count > 9 ? '9+' : count}
    </span>
  );
};
