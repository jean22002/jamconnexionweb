import { Tooltip } from "react-leaflet";
import { useIsAlone } from "../../utils/mapSpread";

export const AloneTooltip = ({ pos, all, children }) =>
  useIsAlone(pos, all) ? (
    <Tooltip direction="top" offset={[0, -10]} className="venue-name-tooltip">{children}</Tooltip>
  ) : null;
