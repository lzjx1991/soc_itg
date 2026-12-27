`timescale 1ns/1ps
module tb_demo_soc;
  wire pad_gpio0;
  wire pad_gpio1;
  wire pad_spi0;
  wire pad_tm0;
  wire pad_vdda;
  demo_soc u_dut (
    .pad_gpio0(pad_gpio0),
    .pad_gpio1(pad_gpio1),
    .pad_spi0(pad_spi0),
    .pad_tm0(pad_tm0),
    .pad_vdda(pad_vdda)
  );
  initial begin
    $display("[tb] demo_soc started");
    #1000;
    $finish;
  end
endmodule
