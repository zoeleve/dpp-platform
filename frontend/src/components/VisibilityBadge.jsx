import { Lock, Users } from 'lucide-react';
import { useTranslation } from 'react-i18next';

// Public is the normal case and gets no label
function VisibilityBadge({ visibility }) {
  const { t } = useTranslation();
  if (!visibility || visibility === 'public') return null;
  const Icon = visibility === 'professional' ? Users : Lock;

  return (
    <span className={`visibility-badge ${visibility}`}>
      <Icon size={12} /> {t(`visibility_${visibility}`)}
    </span>
  );
}

export default VisibilityBadge;
