import { Composition } from "remotion";
import { Lista, duracion, EJEMPLO, type ListaProps } from "./Lista";

// Una sola composicion. El contenido de cada video llega por --props desde
// videos.py, que lo lee de videos/<id>.yaml; la duracion sale del numero de puntos.
export const Root: React.FC = () => (
  <Composition
    id="Lista"
    component={Lista}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={duracion(EJEMPLO)}
    defaultProps={EJEMPLO}
    calculateMetadata={({ props }) => ({ durationInFrames: duracion(props as ListaProps) })}
  />
);
