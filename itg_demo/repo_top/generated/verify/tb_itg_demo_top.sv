`timescale 1ns/1ps
module tb_itg_demo_top;
  wire PAD_GPIO0;
  wire PAD_GPIO1;
  wire PAD_UART0;
  wire PAD_VDDA;
  itg_demo_top u_dut (
    .PAD_GPIO0(PAD_GPIO0),
    .PAD_GPIO1(PAD_GPIO1),
    .PAD_UART0(PAD_UART0),
    .PAD_VDDA(PAD_VDDA)
  );
  initial begin
    $display("[tb] itg_demo_top started");
    #1000;
    $finish;
  end
endmodule
