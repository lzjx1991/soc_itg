module stream_sink (
  input [63:0] s_axis_tdata,
  input s_axis_tvalid,
  input s_axis_tlast,
  input [7:0] s_axis_tkeep,
  input [7:0] s_axis_tstrb,
  output s_axis_tready,
  input s_axis_aclk,
  input s_axis_aresetn
);
endmodule
