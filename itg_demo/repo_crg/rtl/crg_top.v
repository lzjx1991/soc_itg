module crg_top (
  input clk,
  input rst_n,
  input pclk,
  input preset_n,
  input psel,
  input penable,
  input pwrite,
  input [11:0] paddr,
  input [31:0] pwdata,
  output [31:0] prdata,
  output pready,
  output clk_core,
  output rst_sync
);
endmodule
