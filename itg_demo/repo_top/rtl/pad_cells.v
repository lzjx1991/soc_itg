`timescale 1ns/1ps

module pad_wrapper #(parameter CFG_W = 8) (
  inout  wire pad,
  input  wire data_i,
  output wire data_o,
  input  wire oe,
  input  wire ie,
  input  wire [CFG_W-1:0] cfg
);
  assign pad = oe ? data_i : 1'bz;
  assign data_o = ie ? pad : 1'b0;
endmodule

module ana_pad_wrapper (
  inout wire pad
);
endmodule
