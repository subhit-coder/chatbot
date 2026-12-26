export function Mark({ size = 30 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 60 60" aria-hidden="true">
      {Array.from({ length: 12 }, (_, i) => (
        <rect
          key={i}
          x="26"
          y="2"
          width="8"
          height="22"
          rx="4"
          fill="currentColor"
          transform={`rotate(${30 * i} 30 30) rotate(24 30 13)`}
        />
      ))}
    </svg>
  );
}
