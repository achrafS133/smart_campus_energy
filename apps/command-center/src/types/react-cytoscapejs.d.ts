declare module "react-cytoscapejs" {
  import type { Component } from "react";
  import type {
    Core,
    ElementDefinition,
    LayoutOptions,
    Stylesheet,
  } from "cytoscape";

  export interface CytoscapeComponentProps {
    elements: ElementDefinition[];
    layout?: LayoutOptions;
    stylesheet?: Stylesheet[];
    cy?: (cy: Core) => void;
    className?: string;
    style?: React.CSSProperties;
    zoom?: number;
    pan?: { x: number; y: number };
    minZoom?: number;
    maxZoom?: number;
    [key: string]: unknown;
  }

  export default class CytoscapeComponent extends Component<CytoscapeComponentProps> {}
}
