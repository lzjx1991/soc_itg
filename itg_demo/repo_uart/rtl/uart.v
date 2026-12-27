module uart (
  input [31:0] s_apb_paddr,
  input s_apb_pselx,
  input s_apb_penable,
  input s_apb_pwrite,
  input [31:0] s_apb_pwdata,
  output [31:0] s_apb_prdata,
  output s_apb_pready,
  output s_apb_pslverr,
  input s_apb_pclk,
  input s_apb_presetn,
  output uart_tx,
  input uart_rx,
  input ctrl_in,
  input test_en,
  output status_out
);
endmodule
