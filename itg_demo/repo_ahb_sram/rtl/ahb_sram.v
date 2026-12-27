module ahb_sram (
  input [31:0] s_ahb_haddr,
  input [1:0] s_ahb_htrans,
  input s_ahb_hwrite,
  input [2:0] s_ahb_hsize,
  input [2:0] s_ahb_hburst,
  input [31:0] s_ahb_hwdata,
  input s_ahb_hsel,
  output [31:0] s_ahb_hrdata,
  output s_ahb_hready,
  output s_ahb_hresp,
  input s_ahb_hclk,
  input s_ahb_hresetn
);
endmodule
