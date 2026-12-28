import { Tooltip } from "react-leaflet";
import { useIsAlone } from "../../utils/mapSpread";

// Tooltip toujours monté (le démonter pendant un zoom fait planter Leaflet) ; masqué en CSS si le lieu n'est pas seul
export const AloneTooltip = ({ pos, all, children }) => {
  const alone = useIsAlone(pos, all);
  return (
    <Tooltip direction="top" offset={[0, -10]} className="venue-name-tooltip">
      <div className={alone ? "" : "jc-tip-hidden"}>{children}</div>
    </Tooltip>
  );
};
