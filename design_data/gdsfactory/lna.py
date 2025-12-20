from pathlib import Path
import gdsfactory as gf
from gdsfactory import Component
from gdsfactory.typings import LayerSpec

from ihp import PDK, cells, cells2
from capacitors import rfcmim

PDK.activate()

@gf.cell
def lna_160g_stage(
    npn_emitter_width: float = 0.07,
    npn_emitter_length: float = 0.9,
    m: int = 4,
    rfcmim_width: float = 14.28,
    rfcmim_length: float = 9.28,
    rfcmim_width2: float = 3.0,
    rfcmim_length2: float = 31.0,
    ymax_ref: float | None = None,
    emitter_stub_length: float = 94.66,
    output_stub_length: float = 71.0,
    layer_metal2pin: LayerSpec = "Metal2pin",
    layer_metal2draw: LayerSpec = "Metal2drawing",
    layer_topmetal2draw: LayerSpec = "TopMetal2drawing",
    layer_topmetal2pin: LayerSpec = "TopMetal2pin",
    model = "rflna_stage",
)-> Component:
    c = Component()
    rfmim1 = c.add_ref( 
        rfcmim(width=rfcmim_width, length=rfcmim_length))
    rhigh1 = c.add_ref(
        cells.resistors.rhigh(dy = 6.0, dx = 1.9, model="rhigh"))
    rhigh1.xmin = rfmim1.xmax + 0.6
    rhigh1.ymax = rfmim1.ymax if ymax_ref is None else ymax_ref
    rfnpn1 = c.add_ref(
        cells2.npn13G2(emitter_width=npn_emitter_width, emitter_length=npn_emitter_length,Nx=m))
    rfnpn1.rotate(-90)
    rfnpn1.xmin = rfmim1.xmax + 0.6
    rfnpn1.ymax = rhigh1.ymin - 2.0
    
    rsil1 = c.add_ref(
        cells.resistors.rsil(dx=7.5, dy=5.0))
    rsil1.ymin = rhigh1.ymin + 1.7
    rsil1.xmin = rhigh1.xmax + 0.6
    rfcmim2 = c.add_ref(
        rfcmim(width=rfcmim_width2, length=rfcmim_length2))
    rfcmim2.xmin = rsil1.xmax + 0.6
    rfcmim2.y = rfmim1.y

    # add biasing from stage to exterior
    vbb = c.add_ref(
        gf.components.rectangle(
            size=(5.0, 5.0),
            layer=layer_metal2pin
        )
    )
    vbb.xmin = rfmim1.xmin-5.0
    vbb.ymin = rfmim1.ymax + 10.0
    c.add_port(
        name="VBB1", center=(vbb.x, vbb.y), width=5.0, orientation=-90, layer=layer_metal2pin)
    via2acc_vbb1 = c.add_ref(cells.via_array(
        columns = 5,
        rows = 1))
    via2acc_vbb1.x = rhigh1.ports["P1"].center[0]
    via2acc_vbb1.y = rhigh1.ports["P1"].center[1]
    route_bias_rhigh = c.add_ref(gf.components.shapes.L(
        width=5.0,
        size=(rhigh1.xmin-rfmim1.xmin, 10.0),
        layer=layer_metal2draw,
        port_type="electrical"
    ))
    route_bias_rhigh.xmax = via2acc_vbb1.xmax
    route_bias_rhigh.ymin = via2acc_vbb1.ymin
    
    # add grounded stub to emmiter
    gnd = c.add_ref(
        gf.components.rectangle(
            size=(15.0, 3.9),
            layer=layer_topmetal2pin
        ))
    gnd.x = rfnpn1.ports['E'].center[0]
    gnd.ymin = rfnpn1.ports['E'].center[1] - emitter_stub_length
    
    
    # add grounded stud to output
    P = gf.Path()
    P += gf.path.euler(radius=5, angle=-90)  # Circular arc.
    P += gf.path.straight(length=2.0)  # Straight section.
    P += gf.path.euler(radius=5, angle=90)  # Euler bend (aka "racetrack" curve).
    out_stub = Component()
    out_stub_ref = out_stub.add_ref(gf.path.extrude(P, layer=layer_topmetal2draw, width=9.0))
    out_stub_ref.rotate(-90)
    out_stub_ref.xmax = rfcmim2.xmax + 5.0
    out_stub_ref.ymax = rfcmim2.ports['PLUS'].center[1] - 5.0
    
    gnd2 = c.add_ref(
        gf.components.rectangle(
            size=(15.0, 3.9),
            layer=layer_topmetal2pin
        ))
    gnd2.x = out_stub_ref.xmin+4.5
    gnd2.ymin = out_stub_ref.ymin - output_stub_length
    
    c.add_ref(out_stub)


    c.info['model'] = model

    return c

if __name__ == "__main__":
    
    GDS_PATH = Path(__file__).parent.parent.absolute() / "gds"

    c = Component()

    stg1 = c.add_ref(lna_160g_stage())
    stg2 = c.add_ref(
        lna_160g_stage(
            rfcmim_width=1.62, 
            rfcmim_length=4.48, 
            ymax_ref=13.75))
    stg2.xmin = stg1.xmax - 8.0
    stg3 = c.add_ref(
        lna_160g_stage(
            rfcmim_width=1.62, 
            rfcmim_length=6.88, 
            m=2, 
            ymax_ref=13.75))
    stg3.xmin = stg2.xmax - 8.0
    stg4 = c.add_ref(
        lna_160g_stage(
            rfcmim_width=1.62, 
            rfcmim_length=4.48, 
            m=2, 
            rfcmim_width2=5.48, 
            ymax_ref=13.75))
    stg4.xmin = stg3.xmax - 8.0
    cmim_out = c.add_ref(
        rfcmim(width=1.62, length=4.48))
    cmim_out.xmin = stg4.xmax - 3.0
    c.write(GDS_PATH / "ihp_160g_lna.gds")
